"""Issue #17: one-lap speed, race pace and finishing, by comparison group.

Each reconciliation test calls the function the screen will call and checks it
against a figure worked out another way: the raw 2026 rows are pulled with
their own SQL and the averages are redone in pandas, with the groups read
straight from the standings table rather than from `comparison_groups`.
The acceptance tests check the figures spec.md gives for AC-1 to AC-4 and AC-22.
"""

import pandas as pd
import pytest

from dashboard.metrics import (
    average_finishing_position,
    average_places_gained,
    average_qualifying_position,
    fastest_lap_gap,
    finishing_rate,
    q1_gap_to_fastest,
    read_sql,
)

GROUPS = ["haas", "close_rivals", "midfield", "top_four"]

# The latest 2026 round with results, up to the "Through round" value `:rnd`.
LATEST_RACE_ID = """(
    SELECT r."id" FROM "race" r
    WHERE r."year" = 2026 AND r."round" <= :rnd
      AND EXISTS (SELECT 1 FROM "race_result" x WHERE x."race_id" = r."id")
    ORDER BY r."round" DESC LIMIT 1)"""

# 2026 rounds that have results ("season so far"), up to round `:rnd`.
SEASON_RACES = """(
    SELECT r."id" FROM "race" r
    WHERE r."year" = 2026 AND r."round" <= :rnd
      AND EXISTS (SELECT 1 FROM "race_result" x WHERE x."race_id" = r."id"))"""

# Each reconciliation runs at the default (12) and at two past rounds (Issue #27).
ROUNDS = [1, 6, 12]

NOT_A_START = "('DNQ','DNPQ','DNS','DNP','EX')"


def _team_group(engine, rnd) -> dict:
    """constructor_id -> 'haas' | 'close_rivals' | 'other_midfield' | 'top_four'.

    Read from the standings after the latest round: 1-4 top four, 5-8 close
    rivals (Haas aside), any other 2026 starter is the rest of the midfield.
    """
    starters = read_sql(engine, f"""
        SELECT DISTINCT rr."constructor_id" FROM "race_result" rr
        WHERE rr."race_id" IN {SEASON_RACES}
          AND rr."position_text" NOT IN {NOT_A_START}""", {"rnd": rnd})["constructor_id"]
    st = read_sql(engine, f"""
        SELECT "constructor_id", "position_number" FROM "race_constructor_standing"
        WHERE "race_id" = {LATEST_RACE_ID}""", {"rnd": rnd})
    pos = dict(zip(st["constructor_id"], st["position_number"]))
    out = {}
    for c in starters:
        p = pos.get(c)
        if c == "haas":
            out[c] = "haas"
        elif p is not None and p <= 4:
            out[c] = "top_four"
        elif p is not None and p <= 8:
            out[c] = "close_rivals"
        else:
            out[c] = "other_midfield"
    return out


def _tag(df: pd.DataFrame, engine, rnd) -> pd.DataFrame:
    """Add one row per car per group it belongs to (the midfield holds the
    close rivals as well as the rest of the midfield)."""
    team = _team_group(engine, rnd)
    df = df.copy()
    df["g"] = df["constructor_id"].map(team)
    df = df[df["g"].notna()]
    mid = df[df["g"].isin(["close_rivals", "other_midfield"])].assign(g="midfield")
    df = df.assign(g=df["g"].replace({"other_midfield": "_rest"}))
    return pd.concat([df[df["g"] != "_rest"], mid])


def _by_group(df: pd.DataFrame, column: str, how: str = "mean") -> pd.Series:
    return getattr(df.groupby("g")[column], how)().reindex(GROUPS).astype(float)


def _result(fn, engine, rnd=None) -> pd.DataFrame:
    return fn(engine, through_round=rnd).set_index("group").reindex(GROUPS)


def _starts(engine, rnd) -> pd.DataFrame:
    rows = read_sql(engine, f"""
        SELECT "constructor_id", "position_number" AS pos, "positions_gained" AS gained
        FROM "race_result"
        WHERE "race_id" IN {SEASON_RACES} AND "position_text" NOT IN {NOT_A_START}""",
        {"rnd": rnd})
    return _tag(rows, engine, rnd)


def _gap_rows(engine, table: str, column: str, rnd) -> pd.DataFrame:
    """Each car's seconds behind the fastest car of its race, from raw rows."""
    rows = read_sql(engine, f"""
        SELECT "race_id", "constructor_id", "{column}" AS t FROM "{table}"
        WHERE "race_id" IN {SEASON_RACES} AND "{column}" IS NOT NULL""", {"rnd": rnd})
    rows["t"] = rows["t"].astype(float)
    rows["gap"] = (rows["t"] - rows.groupby("race_id")["t"].transform("min")) / 1000
    return _tag(rows, engine, rnd)


# ---- Reconciliation: each figure equals an independent calculation --------

@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac1_average_qualifying_position_reconciles_to_raw_rows(engine, rnd):
    rows = read_sql(engine, f"""
        SELECT "constructor_id", "position_number" AS pos FROM "qualifying_result"
        WHERE "race_id" IN {SEASON_RACES} AND "position_number" IS NOT NULL""", {"rnd": rnd})
    raw = _tag(rows, engine, rnd)
    got = _result(average_qualifying_position, engine, rnd)
    assert (got["average_position"].astype(float) - _by_group(raw, "pos")).abs().max() < 1e-9
    assert (got["cars"].astype(int) == raw.groupby("g").size().reindex(GROUPS)).all()


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac2_q1_gap_reconciles_to_raw_rows(engine, rnd):
    raw = _gap_rows(engine, "qualifying_result", "q1_millis", rnd)
    got = _result(q1_gap_to_fastest, engine, rnd)
    assert (got["gap_seconds"].astype(float) - _by_group(raw, "gap")).abs().max() < 1e-9
    assert (got["cars"].astype(int) == raw.groupby("g").size().reindex(GROUPS)).all()


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac3_average_finishing_position_reconciles_to_raw_rows(engine, rnd):
    raw = _starts(engine, rnd)
    raw = raw[raw["pos"].notna()]
    got = _result(average_finishing_position, engine, rnd)
    assert (got["average_position"].astype(float) - _by_group(raw, "pos")).abs().max() < 1e-9
    assert (got["starts"].astype(int) == raw.groupby("g").size().reindex(GROUPS)).all()


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac3_average_places_gained_reconciles_to_raw_rows(engine, rnd):
    raw = _starts(engine, rnd)
    raw = raw[raw["pos"].notna()]
    got = _result(average_places_gained, engine, rnd)
    assert (got["average_places_gained"].astype(float) - _by_group(raw, "gained")).abs().max() < 1e-9
    assert (got["starts"].astype(int) == raw.groupby("g").size().reindex(GROUPS)).all()


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac4_finishing_rate_reconciles_to_raw_rows(engine, rnd):
    raw = _starts(engine, rnd)
    raw["done"] = raw["pos"].notna().astype(int)
    got = _result(finishing_rate, engine, rnd)
    assert (got["starts"].astype(int) == raw.groupby("g").size().reindex(GROUPS)).all()
    assert (got["classified"].astype(int) == _by_group(raw, "done", "sum")).all()
    assert (got["finishing_rate"].astype(float) - _by_group(raw, "done")).abs().max() < 1e-9


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac22_fastest_lap_gap_reconciles_to_raw_rows(engine, rnd):
    raw = _gap_rows(engine, "fastest_lap", "time_millis", rnd)
    got = _result(fastest_lap_gap, engine, rnd)
    assert (got["gap_seconds"].astype(float) - _by_group(raw, "gap")).abs().max() < 1e-9
    assert (got["laps"].astype(int) == raw.groupby("g").size().reindex(GROUPS)).all()


# ---- Acceptance: the numbers spec.md gives for the default view -----------

def _two_places(series) -> list:
    return [round(float(v), 2) for v in series]


def test_ac1_average_qualifying_position_matches_spec(engine):
    got = _result(average_qualifying_position, engine)
    assert _two_places(got["average_position"]) == [15.21, 11.81, 15.21, 4.53]


def test_ac2_q1_gap_matches_spec(engine):
    got = _result(q1_gap_to_fastest, engine)
    assert _two_places(got["gap_seconds"]) == [1.25, 0.95, 1.54, 0.39]


def test_ac3_average_finishing_position_matches_spec(engine):
    got = _result(average_finishing_position, engine)
    assert _two_places(got["average_position"]) == [12.75, 10.22, 12.19, 4.78]


def test_ac3_average_places_gained_matches_spec(engine):
    got = _result(average_places_gained, engine)
    assert _two_places(got["average_places_gained"]) == [1.65, 1.58, 2.20, 0.16]


def test_ac4_finishing_rate_matches_spec(engine):
    got = _result(finishing_rate, engine)
    assert [round(float(v) * 100, 1) for v in got["finishing_rate"]] == [83.3, 92.8, 77.9, 88.2]
    assert list(got["classified"].astype(int)) == [20, 64, 109, 82]
    assert list(got["starts"].astype(int)) == [24, 69, 140, 93]


def test_ac22_fastest_lap_gap_matches_spec(engine):
    got = _result(fastest_lap_gap, engine)
    assert _two_places(got["gap_seconds"]) == [2.51, 1.90, 2.69, 0.72]
    assert list(got["laps"].astype(int)) == [23, 69, 139, 90]
