"""Issue #18: points per start, and the gap to Haas split into three parts.

Each reconciliation test calls the function the screen will call and checks it
against a figure worked out another way: the raw 2026 (and earlier) result
rows are pulled with their own SQL and the sums are redone in pandas, with
groups read straight from the standings table rather than from
`comparison_groups`. The acceptance tests check the figures spec.md gives.
"""

import math

import pandas as pd
import pytest

from dashboard.metrics import (
    expected_points_by_grid,
    finishing_cost,
    points_gap_split,
    points_per_start,
    read_sql,
    starting_position_cost,
)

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


def _raw(engine, rnd=12):
    """Every start since 2022 (2026 up to round `rnd`), one row each, with the
    team's 2026 group.

    Groups come from the standings after round `rnd`: positions 1-4 top
    four, 5-8 close rivals (Haas excluded), other 2026 starters midfield.
    """
    # The non-start list and "classified = has a finishing position" mirror the
    # rules in dashboard/metrics.py (_NOT_A_START); keep the two in step.
    rows = read_sql(engine, """
        SELECT r."year", rr."constructor_id", rr."grid_position_number" AS grid,
               COALESCE(rr."points", 0) AS pts, rr."position_number" AS pos
        FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
        WHERE r."year" >= 2022 AND (r."year" < 2026 OR r."round" <= :rnd)
          AND rr."position_text" NOT IN ('DNQ','DNPQ','DNS','DNP','EX')""", {"rnd": rnd})
    standing = read_sql(engine, f"""
        SELECT "constructor_id", "position_number" FROM "race_constructor_standing"
        WHERE "race_id" = {RACE_AT_ROUND}""", {"rnd": rnd})
    place = dict(zip(standing["constructor_id"], standing["position_number"]))
    rows["pts"] = rows["pts"].astype(float)

    def label(team):
        if team == "haas":
            return "haas"
        p = place.get(team)
        if p is not None and p <= 4:
            return "top_four"
        if p is not None and p <= 8:
            return "close_rivals"
        return "midfield_rest"

    rows["grp"] = rows["constructor_id"].map(label)
    return rows


def _groups(season):
    """The four comparison sets of 2026 starts; the midfield includes the close rivals."""
    return {
        "haas": season[season["grp"] == "haas"],
        "close_rivals": season[season["grp"] == "close_rivals"],
        "midfield": season[season["grp"].isin(["close_rivals", "midfield_rest"])],
        "top_four": season[season["grp"] == "top_four"],
    }


def _independent_split(engine, first_year=2026, rnd=12):
    raw = _raw(engine, rnd)
    season = raw[raw["year"] == 2026]
    sets = _groups(season)
    curve = (raw[(raw["year"] >= first_year) & raw["grid"].notna()]
             .groupby("grid")["pts"].mean())
    ppsv = {k: v["pts"].sum() / len(v) for k, v in sets.items()}
    expected = {k: v.dropna(subset=["grid"])["grid"].map(curve).mean()
                for k, v in sets.items()}
    haas = sets["haas"]
    classified = haas["pos"].notna().sum()
    haas_rate = classified / len(haas)
    haas_ppcs = haas["pts"].sum() / classified
    out = {}
    for name in ("close_rivals", "midfield", "top_four"):
        gap = ppsv[name] - ppsv["haas"]
        start = expected[name] - expected["haas"]
        row = {"gap": gap, "start": start, "group_expected": expected[name],
               "haas_expected": expected["haas"]}
        if name != "top_four":
            rate = sets[name]["pos"].notna().sum() / len(sets[name])
            finish = (rate - haas_rate) * haas_ppcs
            row.update(rate=rate, haas_rate=haas_rate, haas_ppcs=haas_ppcs,
                       finish=finish, pace=gap - start - finish)
        out[name] = row
    return out, ppsv, sets, curve


# --- reconciliation -------------------------------------------------------

@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac5_points_per_start_reconcile_to_result_rows(engine, rnd):
    """Points per start, starts and points per group equal a pandas re-add of
    the raw result rows."""
    got = points_per_start(engine, through_round=rnd).set_index("group")
    _, ppsv, sets, _ = _independent_split(engine, rnd=rnd)
    assert set(got.index) == {"haas", "close_rivals", "midfield", "top_four"}
    for name, rows in sets.items():
        assert int(got.loc[name, "starts"]) == len(rows)
        assert float(got.loc[name, "points"]) == pytest.approx(rows["pts"].sum())
        assert float(got.loc[name, "points_per_start"]) == pytest.approx(ppsv[name], abs=1e-9)


@pytest.mark.parametrize("rnd", ROUNDS)
@pytest.mark.parametrize("first_year", [2026, 2025, 2022])
def test_ac24_grid_curve_reconciles_to_result_rows(engine, first_year, rnd):
    """Expected points by grid slot equal the mean points per slot re-worked
    from the raw rows, for each of the three curves."""
    got = expected_points_by_grid(engine, first_year, through_round=rnd).set_index("grid_position")
    raw = _raw(engine, rnd)
    rows = raw[(raw["year"] >= first_year) & raw["grid"].notna()]
    want = rows.groupby("grid")["pts"].agg(["mean", "size"])
    assert {float(g) for g in got.index} == {float(g) for g in want.index}
    for slot, w in want.iterrows():
        assert float(got.loc[slot, "expected_points"]) == pytest.approx(w["mean"], abs=1e-9)
        assert int(got.loc[slot, "starts"]) == int(w["size"])


@pytest.mark.parametrize("rnd", ROUNDS)
@pytest.mark.parametrize("first_year", [2026, 2025, 2022])
def test_ac24_starting_position_cost_reconciles(engine, first_year, rnd):
    got = starting_position_cost(engine, first_year, through_round=rnd).set_index("group")
    want, *_ = _independent_split(engine, first_year, rnd)
    assert set(got.index) == {"close_rivals", "midfield", "top_four"}
    for name, w in want.items():
        assert float(got.loc[name, "group_expected"]) == pytest.approx(w["group_expected"], abs=1e-9)
        assert float(got.loc[name, "haas_expected"]) == pytest.approx(w["haas_expected"], abs=1e-9)
        assert float(got.loc[name, "cost"]) == pytest.approx(w["start"], abs=1e-9)


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac5_finishing_cost_reconciles(engine, rnd):
    got = finishing_cost(engine, through_round=rnd).set_index("group")
    want, *_ = _independent_split(engine, rnd=rnd)
    assert set(got.index) == {"close_rivals", "midfield"}
    for name in ("close_rivals", "midfield"):
        w = want[name]
        assert float(got.loc[name, "finishing_rate"]) == pytest.approx(w["rate"], abs=1e-9)
        assert float(got.loc[name, "haas_finishing_rate"]) == pytest.approx(w["haas_rate"], abs=1e-9)
        assert float(got.loc[name, "haas_points_per_classified_start"]) == pytest.approx(w["haas_ppcs"], abs=1e-9)
        assert float(got.loc[name, "cost"]) == pytest.approx(w["finish"], abs=1e-9)


@pytest.mark.parametrize("rnd", ROUNDS)
@pytest.mark.parametrize("first_year", [2026, 2025, 2022])
def test_ac5_gap_split_reconciles(engine, first_year, rnd):
    """Gap and each part equal the independent working; the three parts add
    back to the gap exactly (nothing is rounded before the sum)."""
    got = points_gap_split(engine, first_year, through_round=rnd).set_index("group")
    want, *_ = _independent_split(engine, first_year, rnd)
    assert set(got.index) == {"close_rivals", "midfield", "top_four"}
    for name, w in want.items():
        assert float(got.loc[name, "gap"]) == pytest.approx(w["gap"], abs=1e-9)
        assert float(got.loc[name, "starting_position_cost"]) == pytest.approx(w["start"], abs=1e-9)
    for name in ("close_rivals", "midfield"):
        w, r = want[name], got.loc[name]
        assert float(r["finishing_cost"]) == pytest.approx(w["finish"], abs=1e-9)
        assert float(r["race_pace_cost"]) == pytest.approx(w["pace"], abs=1e-9)
        parts = (float(r["starting_position_cost"]) + float(r["finishing_cost"])
                 + float(r["race_pace_cost"]))
        assert parts == pytest.approx(float(r["gap"]), abs=1e-9)
    for part in ("finishing_cost", "race_pace_cost"):
        assert math.isnan(float(got.loc["top_four", part]))


# --- acceptance -----------------------------------------------------------

def test_ac5_points_per_start_after_round_12(engine):
    """Haas 0.83, close rivals 2.01, midfield 1.09, top four 11.17, on the
    starts of rounds 1 to 12 (24, 69, 140 and 93 starts)."""
    got = points_per_start(engine).set_index("group")
    assert {k: round(float(v), 2) for k, v in got["points_per_start"].items()} == {
        "haas": 0.83, "close_rivals": 2.01, "midfield": 1.09, "top_four": 11.17}
    assert {k: int(v) for k, v in got["starts"].items()} == {
        "haas": 24, "close_rivals": 69, "midfield": 140, "top_four": 93}


def test_ac5_gap_to_close_rivals_and_midfield_split_in_three(engine):
    got = points_gap_split(engine).set_index("group")
    two = lambda group, col: round(float(got.loc[group, col]), 2)
    assert (two("close_rivals", "gap"), two("close_rivals", "starting_position_cost"),
            two("close_rivals", "race_pace_cost"), two("close_rivals", "finishing_cost")) == (
        1.18, 1.41, -0.32, 0.09)
    assert (two("midfield", "gap"), two("midfield", "starting_position_cost"),
            two("midfield", "race_pace_cost"), two("midfield", "finishing_cost")) == (
        0.26, 0.51, -0.20, -0.05)
    for group in ("close_rivals", "midfield"):
        r = got.loc[group]
        total = (float(r["starting_position_cost"]) + float(r["race_pace_cost"])
                 + float(r["finishing_cost"]))
        assert abs(total - float(r["gap"])) <= 0.01


def test_ac5_top_four_starting_position_cost_beside_gap(engine):
    got = points_gap_split(engine).set_index("group")
    assert round(float(got.loc["top_four", "starting_position_cost"]), 2) == 10.11
    assert round(float(got.loc["top_four", "gap"]), 2) == 10.34


def test_ac5_parts_are_unrounded(engine):
    """Parts are not rounded early: the race pace part is the gap minus the
    other two to the last decimal, and the numbers carry more than 2 decimals."""
    got = points_gap_split(engine).set_index("group")
    for group in ("close_rivals", "midfield"):
        r = got.loc[group]
        pace = float(r["gap"]) - float(r["starting_position_cost"]) - float(r["finishing_cost"])
        assert float(r["race_pace_cost"]) == pytest.approx(pace, abs=1e-12)
        assert float(r["gap"]) != round(float(r["gap"]), 2)


def test_ac24_starting_position_and_race_pace_on_three_curves(engine):
    """Close rivals: starting position cost 1.41 / 0.98 / 1.09 and race pace
    part -0.32 / 0.11 / 0.00 on the 2026, 2025-26 and 2022-26 curves."""
    start, pace = [], []
    for first_year in (2026, 2025, 2022):
        row = points_gap_split(engine, first_year).set_index("group").loc["close_rivals"]
        start.append(round(float(row["starting_position_cost"]), 2))
        pace.append(round(float(row["race_pace_cost"]), 2))
    assert start == [1.41, 0.98, 1.09]
    assert pace == [-0.32, 0.11, 0.00]


def test_ac24_midfield_on_three_curves(engine):
    """Midfield: starting position cost 0.51 / 0.34 / 0.36 and race pace part
    -0.20 / -0.02 / -0.04 on the 2026, 2025-26 and 2022-26 curves."""
    start, pace = [], []
    for first_year in (2026, 2025, 2022):
        row = points_gap_split(engine, first_year).set_index("group").loc["midfield"]
        start.append(round(float(row["starting_position_cost"]), 2))
        pace.append(round(float(row["race_pace_cost"]), 2))
    assert start == [0.51, 0.34, 0.36]
    assert pace == [-0.20, -0.02, -0.04]
