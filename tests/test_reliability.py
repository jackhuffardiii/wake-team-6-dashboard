"""Issue #19: reliability by comparison group (screen 2), data side.

Each reconciliation test calls the function the screen will call and checks it
against a figure worked out another way: the raw 2026 rows are pulled with
their own SQL, and the failures and the grid-slot curve are redone in pandas,
with the groups read straight from the standings table rather than from
`comparison_groups`. The acceptance tests check the figures spec.md gives for
AC-8, AC-9 and AC-10.
"""

import pandas as pd
import pytest

from dashboard.metrics import points_lost_to_failures, read_sql, reliability_rates

GROUPS = ["haas", "close_rivals", "midfield", "top_four"]
INCIDENT_REASONS = ["Accident", "Collision", "Collision damage", "Car damaged"]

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


def _entries(engine, rnd=12) -> pd.DataFrame:
    """Every 2026 race entry (a start or a DNS) up to round `rnd`, tagged with its group(s).

    A car in the close rivals appears twice, once as `close_rivals` and once
    as `midfield`, because the midfield holds the close rivals too.
    """
    rows = read_sql(engine, """
        SELECT rr."constructor_id", rr."position_text", rr."position_number",
               rr."reason_retired", rr."grid_position_number" AS grid,
               COALESCE(rr."points", 0)::float8 AS pts
        FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
        WHERE r."year" = 2026 AND r."round" <= :rnd
          AND rr."position_text" NOT IN ('DNQ','DNPQ','DNP','EX')""", {"rnd": rnd})
    st = read_sql(engine, f"""
        SELECT "constructor_id", "position_number" AS p
        FROM "race_constructor_standing" WHERE "race_id" = {RACE_AT_ROUND}""", {"rnd": rnd})
    pos = dict(zip(st["constructor_id"], st["p"]))

    def group(c):
        p = pos.get(c)
        if c == "haas":
            return "haas"
        if p is not None and p <= 4:
            return "top_four"
        if p is not None and p <= 8:
            return "close_rivals"
        return "other_midfield"

    rows["g"] = rows["constructor_id"].map(group)
    not_classified = rows["position_number"].isna()
    rows["incident"] = not_classified & rows["reason_retired"].isin(INCIDENT_REASONS)
    rows["mechanical"] = (
        not_classified
        & rows["reason_retired"].notna()
        & ~rows["reason_retired"].isin(INCIDENT_REASONS)
    )
    # The grid-slot curve: mean points of every team's starts (not DNS) per slot.
    starts = rows[(rows["position_text"] != "DNS") & rows["grid"].notna()]
    curve = starts.groupby("grid")["pts"].mean()
    rows["expected"] = rows["grid"].map(curve).fillna(0.0)
    rows["lost"] = rows["expected"].where(rows["mechanical"], 0.0)

    mid = rows[rows["g"].isin(["close_rivals", "other_midfield"])].assign(g="midfield")
    tagged = rows[rows["g"] != "other_midfield"]
    return pd.concat([tagged, mid])


def _by_group(df: pd.DataFrame, how: str, column: str | None = None) -> pd.Series:
    grouped = df.groupby("g") if column is None else df.groupby("g")[column]
    return getattr(grouped, how)().reindex(GROUPS).astype(float)


def _result(fn, engine, rnd=None) -> pd.DataFrame:
    return fn(engine, through_round=rnd).set_index("group").reindex(GROUPS)


# ---- Reconciliation: each figure equals an independent calculation --------

@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac8_reliability_rates_reconcile_to_raw_rows(engine, rnd):
    e = _entries(engine, rnd)
    got = _result(reliability_rates, engine, rnd)
    entries = _by_group(e, "size")
    for col, flag in [("mechanical_failures", "mechanical"), ("incidents", "incident")]:
        assert (got[col].astype(float) == _by_group(e, "sum", flag)).all(), col
    assert (got["entries"].astype(float) == entries).all()
    for rate, flag in [("mechanical_failure_rate", "mechanical"), ("incident_rate", "incident")]:
        expected = _by_group(e, "sum", flag) / entries
        assert ((got[rate].astype(float) - expected).abs() < 1e-9).all(), rate


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac10_points_lost_reconcile_to_raw_rows(engine, rnd):
    e = _entries(engine, rnd)
    got = _result(points_lost_to_failures, engine, rnd)
    assert (got["entries"].astype(float) == _by_group(e, "size")).all()
    assert (got["mechanical_failures"].astype(float) == _by_group(e, "sum", "mechanical")).all()
    lost = _by_group(e, "sum", "lost")
    assert ((got["points_lost"].astype(float) - lost).abs() < 1e-9).all()
    per_entry = lost / _by_group(e, "size")
    assert ((got["points_lost_per_entry"].astype(float) - per_entry).abs() < 1e-9).all()


# ---- Acceptance: the figures spec.md gives --------------------------------

def test_ac8_mechanical_failure_and_incident_rates_after_round_12(engine):
    got = _result(reliability_rates, engine)
    assert list(got["entries"]) == [24, 72, 144, 96]
    assert list(got["mechanical_failures"]) == [3, 7, 28, 9]
    assert list(got["incidents"]) == [1, 1, 5, 5]
    assert [round(float(x) * 100, 1) for x in got["mechanical_failure_rate"]] == [12.5, 9.7, 19.4, 9.4]
    assert [round(float(x) * 100, 1) for x in got["incident_rate"]] == [4.2, 1.4, 3.5, 5.2]


def test_ac9_mclaren_round_2_non_starters_count_as_top_four_failures(engine):
    # The two cars: McLaren, round 2, did not start (DNS), reason Electrical.
    dns = read_sql(engine, """
        SELECT COUNT(*) AS n FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
        WHERE r."year" = 2026 AND r."round" = 2 AND rr."constructor_id" = 'mclaren'
          AND rr."position_text" = 'DNS' AND rr."reason_retired" = 'Electrical'""")["n"].iloc[0]
    assert dns == 2
    # Failures among the top four's started cars only (DNS rows left out).
    started = read_sql(engine, f"""
        SELECT COUNT(*) AS n FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
        JOIN "race_constructor_standing" s
          ON s."constructor_id" = rr."constructor_id" AND s."race_id" = {LATEST_RACE_ID}
        WHERE r."year" = 2026 AND s."position_number" <= 4
          AND rr."position_text" NOT IN ('DNQ','DNPQ','DNP','EX','DNS')
          AND rr."position_number" IS NULL AND rr."reason_retired" IS NOT NULL
          AND rr."reason_retired" NOT IN ('Accident','Collision','Collision damage','Car damaged')
    """)["n"].iloc[0]
    top_four = _result(reliability_rates, engine).loc["top_four"]
    assert top_four["mechanical_failures"] == started + 2 == 9


def test_ac10_points_lost_per_entry_after_round_12(engine):
    got = _result(points_lost_to_failures, engine)
    assert [round(float(x), 2) for x in got["points_lost_per_entry"]] == [0.07, 0.19, 0.15, 0.92]


def test_ac10_failure_with_no_grid_slot_counts_as_zero_points_lost(engine):
    # Spec: three midfield failures have no grid position and cost 0 points.
    no_grid = read_sql(engine, f"""
        SELECT COUNT(*) AS n FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
        JOIN "race_constructor_standing" s
          ON s."constructor_id" = rr."constructor_id" AND s."race_id" = {LATEST_RACE_ID}
        WHERE r."year" = 2026 AND s."position_number" > 4 AND rr."constructor_id" <> 'haas'
          AND rr."position_text" NOT IN ('DNQ','DNPQ','DNP','EX')
          AND rr."position_number" IS NULL AND rr."reason_retired" IS NOT NULL
          AND rr."reason_retired" NOT IN ('Accident','Collision','Collision damage','Car damaged')
          AND rr."grid_position_number" IS NULL""")["n"].iloc[0]
    assert no_grid == 3
    e = _entries(engine)
    assert (e.loc[e["mechanical"] & e["grid"].isna(), "lost"] == 0).all()
    got = _result(points_lost_to_failures, engine)
    # Only the failures with a grid slot add points: the sum matches pandas'.
    assert abs(float(got.loc["midfield", "points_lost"]) - e.loc[e["g"] == "midfield", "lost"].sum()) < 1e-9
