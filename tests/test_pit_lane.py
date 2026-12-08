"""Issue #20: the pit lane (screen 3), data side.

Each reconciliation test calls the function the screen will call and checks it
against a figure worked out another way: the raw 2026 pit stops and race
results are pulled with their own SQL, and the medians, sums and means are
redone in pandas, with the comparison groups read straight from the standings
table rather than from `comparison_groups`. The acceptance tests check the
figures spec.md gives for AC-11, AC-13 and AC-14 (built for round 12; the
round option comes later, in #27).
"""

import pandas as pd
import pytest

from dashboard.metrics import (
    pit_stop_gap_by_race,
    pit_stop_gap_season,
    pit_time_gap_by_race,
    pit_time_gap_season,
    read_sql,
    stops_per_classified_car,
)

COMPARISON = ["close_rivals", "midfield", "top_four"]
GROUPS = ["haas"] + COMPARISON

LATEST_RACE_ID = """(
    SELECT r."id" FROM "race" r
    WHERE r."year" = 2026
      AND EXISTS (SELECT 1 FROM "race_result" x WHERE x."race_id" = r."id")
    ORDER BY r."round" DESC LIMIT 1)"""

# The same, cut off at the "Through round" value `:rnd` (Issue #27).
RACE_AT_ROUND = """(
    SELECT r."id" FROM "race" r
    WHERE r."year" = 2026 AND r."round" <= :rnd
      AND EXISTS (SELECT 1 FROM "race_result" x WHERE x."race_id" = r."id")
    ORDER BY r."round" DESC LIMIT 1)"""

# Each reconciliation runs at the default (12) and at two past rounds.
ROUNDS = [1, 6, 12]


def _group_of(engine, rnd=12) -> dict:
    """Constructor -> the groups it belongs to, from the standings after round `rnd`.

    A close-rivals or other-midfield team is also in the midfield, so those
    constructors map to two names.
    """
    st = read_sql(engine, f"""
        SELECT "constructor_id", "position_number" AS p
        FROM "race_constructor_standing" WHERE "race_id" = {RACE_AT_ROUND}""", {"rnd": rnd})
    pos = dict(zip(st["constructor_id"], st["p"]))
    starters = read_sql(engine, """
        SELECT DISTINCT rr."constructor_id"
        FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
        WHERE r."year" = 2026 AND r."round" <= :rnd
          AND rr."position_text" NOT IN ('DNQ','DNPQ','DNS','DNP','EX')""", {"rnd": rnd})
    out = {}
    for c in starters["constructor_id"]:
        p = pos.get(c)
        if c == "haas":
            out[c] = ["haas"]
        elif p is not None and p <= 4:
            out[c] = ["top_four"]
        elif p is not None and p <= 8:
            out[c] = ["close_rivals", "midfield"]
        else:
            out[c] = ["midfield"]
    return out


def _stops(engine, rnd=12) -> pd.DataFrame:
    """Every 2026 pit stop up to round `rnd`, one row each, with the race round."""
    return read_sql(engine, """
        SELECT ps."race_id", r."round", ps."driver_id", ps."constructor_id",
               ps."time_millis"::float8 AS ms
        FROM "pit_stop" ps JOIN "race" r ON r."id" = ps."race_id"
        WHERE r."year" = 2026 AND r."round" <= :rnd""", {"rnd": rnd})


def _classified(engine, rnd=12) -> pd.DataFrame:
    """Every 2026 classified result (a finishing position) up to round `rnd`, one row each."""
    return read_sql(engine, """
        SELECT rr."race_id", r."round", rr."driver_id", rr."constructor_id"
        FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
        WHERE r."year" = 2026 AND r."round" <= :rnd
          AND rr."position_number" IS NOT NULL""", {"rnd": rnd})


def _tag(df: pd.DataFrame, groups: dict) -> pd.DataFrame:
    """One row per (row, group it belongs to); rows from teams outside the groups drop out."""
    df = df.assign(g=df["constructor_id"].map(groups)).dropna(subset=["g"])
    return df.explode("g")


def _expected_stop_gap(engine, rnd=12) -> pd.DataFrame:
    """Per race and group: Haas's median stop minus the group's, in seconds."""
    s = _tag(_stops(engine, rnd), _group_of(engine, rnd))
    med = s.groupby(["race_id", "round", "g"])["ms"].median().unstack("g")
    rows = []
    for g in COMPARISON:
        both = med[["haas", g]].dropna()
        for (race_id, rnd), r in both.iterrows():
            rows.append((race_id, rnd, g, (r["haas"] - r[g]) / 1000))
    return (pd.DataFrame(rows, columns=["race_id", "round", "group", "gap"])
            .sort_values(["round", "group"]).reset_index(drop=True))


def _expected_time_gap(engine, rnd=12) -> pd.DataFrame:
    """Per race and group: Haas's pit-lane seconds per classified car minus the group's.

    Total stop time of the classified cars (a classified car with no stops
    adds 0), divided by the number of classified cars.
    """
    groups = _group_of(engine, rnd)
    cars = _tag(_classified(engine, rnd), groups)
    stops = _stops(engine, rnd).groupby(["race_id", "driver_id"])["ms"].sum()
    cars["total"] = [stops.get((r, d), 0.0) for r, d in zip(cars["race_id"], cars["driver_id"])]
    per_car = cars.groupby(["race_id", "round", "g"])["total"].mean().unstack("g") / 1000
    rows = []
    for g in COMPARISON:
        both = per_car[["haas", g]].dropna()
        for (race_id, rnd), r in both.iterrows():
            rows.append((race_id, rnd, g, r["haas"], r[g], r["haas"] - r[g]))
    return (pd.DataFrame(rows, columns=["race_id", "round", "group", "haas", "other", "gap"])
            .sort_values(["round", "group"]).reset_index(drop=True))


def _by_group(df: pd.DataFrame) -> pd.DataFrame:
    return df.set_index("group").reindex(COMPARISON)


# ---- Reconciliation: each figure equals an independent calculation --------

@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac11_stop_gap_by_race_reconciles_to_raw_stops(engine, rnd):
    want = _expected_stop_gap(engine, rnd)
    got = pit_stop_gap_by_race(engine, through_round=rnd).sort_values(["round", "group"]).reset_index(drop=True)
    assert len(got) == len(want)
    assert list(got["race_id"]) == list(want["race_id"])
    assert list(got["group"]) == list(want["group"])
    assert (got["gap_seconds"].astype(float) - want["gap"]).abs().max() < 1e-6


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac11_stop_gap_season_mean_reconciles_to_raw_stops(engine, rnd):
    want = _expected_stop_gap(engine, rnd).groupby("group")["gap"].agg(["mean", "size"]).reindex(COMPARISON)
    got = _by_group(pit_stop_gap_season(engine, through_round=rnd))
    assert (got["gap_seconds"].astype(float) - want["mean"]).abs().max() < 1e-6
    assert list(got["races"].astype(int)) == list(want["size"])


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac13_time_gap_by_race_reconciles_to_raw_stops(engine, rnd):
    want = _expected_time_gap(engine, rnd)
    got = pit_time_gap_by_race(engine, through_round=rnd).sort_values(["round", "group"]).reset_index(drop=True)
    assert len(got) == len(want)
    assert list(got["race_id"]) == list(want["race_id"])
    assert list(got["group"]) == list(want["group"])
    assert (got["haas_seconds_per_car"].astype(float) - want["haas"]).abs().max() < 1e-6
    assert (got["group_seconds_per_car"].astype(float) - want["other"]).abs().max() < 1e-6
    assert (got["gap_seconds"].astype(float) - want["gap"]).abs().max() < 1e-6


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac13_time_gap_season_mean_reconciles_to_raw_stops(engine, rnd):
    want = _expected_time_gap(engine, rnd).groupby("group")["gap"].agg(["mean", "size"]).reindex(COMPARISON)
    got = _by_group(pit_time_gap_season(engine, through_round=rnd))
    assert (got["gap_seconds"].astype(float) - want["mean"]).abs().max() < 1e-6
    assert list(got["races"].astype(int)) == list(want["size"])


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac14_stops_per_car_reconcile_to_raw_stops(engine, rnd):
    groups = _group_of(engine, rnd)
    cars = _tag(_classified(engine, rnd), groups)
    stops = _stops(engine, rnd).groupby(["race_id", "driver_id"]).size()
    cars["n"] = [int(stops.get((r, d), 0)) for r, d in zip(cars["race_id"], cars["driver_id"])]
    want = cars.groupby("g").agg(stops=("n", "sum"), starts=("n", "size")).reindex(GROUPS)
    got = stops_per_classified_car(engine, through_round=rnd).set_index("group").reindex(GROUPS)
    assert list(got.index) == GROUPS
    assert list(got["stops"].astype(int)) == list(want["stops"])
    assert list(got["classified_starts"].astype(int)) == list(want["starts"])
    ratio = want["stops"] / want["starts"]
    assert (got["stops_per_car"].astype(float) - ratio).abs().max() < 1e-9


# ---- Acceptance: the figures spec.md gives ---------------------------------

def test_ac11_one_gap_per_race_per_group(engine):
    got = pit_stop_gap_by_race(engine)
    assert set(got["group"]) == set(COMPARISON)
    assert not got.duplicated(["race_id", "group"]).any()
    assert got["round"].between(1, 12).all()


def test_ac11_season_mean_gap_per_stop_matches_spec(engine):
    got = _by_group(pit_stop_gap_season(engine))["gap_seconds"].astype(float)
    assert [round(v, 2) for v in got] == [1.50, 1.30, 1.88]
    assert (got > 0).all(), "Haas should be slower than all three groups"


def test_ac13_season_mean_time_gap_matches_spec(engine):
    got = _by_group(pit_time_gap_season(engine))
    assert [round(v, 2) for v in got["gap_seconds"].astype(float)] == [4.50, -0.05, 0.13]
    assert list(got["races"].astype(int)) == [11, 11, 11]


def test_ac14_stops_per_classified_car_match_spec(engine):
    got = stops_per_classified_car(engine).set_index("group").reindex(GROUPS)
    assert list(got["stops"].astype(int)) == [32, 99, 180, 144]
    assert list(got["classified_starts"].astype(int)) == [20, 64, 109, 82]
    assert [round(v, 2) for v in got["stops_per_car"].astype(float)] == [1.60, 1.55, 1.65, 1.76]
