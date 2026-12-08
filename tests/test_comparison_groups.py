"""Issue #16: comparison groups, standings tie-out and front-to-close-rivals gap.

Each reconciliation test calls the function the screen will call and checks it
against an independent SQL answer (or an independent calculation in Python on
the raw standings rows). The acceptance tests check the figures spec.md gives.
"""

import pandas as pd
import pytest

from conftest import scalar
from dashboard.metrics import (
    comparison_groups,
    front_to_close_rivals_gap,
    read_sql,
    standings_tie_out,
)

# The latest 2026 round that has results (trap 2: race lists all 23 rounds).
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


def _ids(frame, group):
    return set(frame.loc[frame["group"] == group, "constructor_id"])


# --- reconciliation -------------------------------------------------------

@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac7_groups_reconcile_to_standings_and_starts(engine, rnd):
    """Groups from the function match groups built another way: positions from
    the standings table, and 'has a 2026 start' from race_result, both cut
    off at the chosen round."""
    got = comparison_groups(engine, through_round=rnd)
    standing = read_sql(engine, f"""
        SELECT "constructor_id", "position_number"
        FROM "race_constructor_standing" WHERE "race_id" = {RACE_AT_ROUND}""", {"rnd": rnd})
    starters = set(read_sql(engine, """
        SELECT DISTINCT rr."constructor_id" FROM "race_result" rr
        JOIN "race" r ON r."id" = rr."race_id"
        WHERE r."year" = 2026 AND r."round" <= :rnd
          AND rr."position_text" NOT IN ('DNQ','DNPQ','DNS','DNP','EX')""", {"rnd": rnd})["constructor_id"])
    pos = dict(zip(standing["constructor_id"], standing["position_number"]))
    top = {c for c, p in pos.items() if p <= 4 and c != "haas"}
    close = {c for c, p in pos.items() if 5 <= p <= 8 and c != "haas"}
    rest = starters - top - close - {"haas"}
    assert _ids(got, "top_four") == top
    assert _ids(got, "close_rivals") == close
    assert _ids(got, "other_midfield") == rest
    assert _ids(got, "haas") == {"haas"}
    assert len(got) == len(starters)


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac6_tie_out_reconciles_to_race_results(engine, rnd):
    """Grand Prix and sprint points equal the standings total, team by team,
    where the Grand Prix and sprint sums are re-added here from the result
    tables, up to the chosen round."""
    got = standings_tie_out(engine, through_round=rnd).set_index("constructor_id")
    independent = read_sql(engine, f"""
        SELECT s."constructor_id",
          (SELECT COALESCE(SUM(rr."points"), 0) FROM "race_result" rr
             JOIN "race" r ON r."id" = rr."race_id"
             WHERE r."year" = 2026 AND r."round" <= :rnd
               AND rr."constructor_id" = s."constructor_id") AS gp,
          (SELECT COALESCE(SUM(sp."points"), 0) FROM "sprint_race_result" sp
             JOIN "race" r ON r."id" = sp."race_id"
             WHERE r."year" = 2026 AND r."round" <= :rnd
               AND sp."constructor_id" = s."constructor_id") AS sprint,
          s."points" AS total
        FROM "race_constructor_standing" s
        WHERE s."race_id" = {RACE_AT_ROUND}""", {"rnd": rnd}).set_index("constructor_id")
    assert set(got.index) == set(independent.index)
    for team, row in independent.iterrows():
        assert float(got.loc[team, "grand_prix_points"]) == float(row["gp"])
        assert float(got.loc[team, "sprint_points"]) == float(row["sprint"])
        assert float(got.loc[team, "standings_points"]) == float(row["total"])


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac25_gap_reconciles_to_standings_rows(engine, rnd):
    """The gap per season equals the ratio worked out in Python from the raw
    standings rows (2006 to 2025 final standings, 2026 after the chosen round)."""
    got = front_to_close_rivals_gap(engine, through_round=rnd).set_index("year")
    rows = read_sql(engine, f"""
        SELECT "year", "position_number", "points" FROM "season_constructor_standing"
        WHERE "year" BETWEEN 2006 AND 2025 AND "position_number" IS NOT NULL
        UNION ALL
        SELECT 2026, s."position_number", s."points" FROM "race_constructor_standing" s
        WHERE s."race_id" = {RACE_AT_ROUND} AND s."position_number" IS NOT NULL""", {"rnd": rnd})
    expected = {}
    for year, g in rows.groupby("year"):
        front = g.loc[g["position_number"] <= 4, "points"].astype(float).mean()
        close = g.loc[g["position_number"].between(5, 8), "points"].astype(float).mean()
        expected[year] = front / close
    assert set(got.index) == set(expected) == set(range(2006, 2027))
    for year, ratio in expected.items():
        assert abs(float(got.loc[year, "gap"]) - ratio) < 1e-9
    widest = pd.Series(expected).rank(ascending=False, method="min")
    for year, rk in widest.items():
        assert int(got.loc[year, "rank"]) == int(rk)


# --- acceptance -----------------------------------------------------------

def test_ac7_groups_after_round_12(engine):
    """After round 12: top four, close rivals, midfield, and Haas on its own."""
    got = comparison_groups(engine)
    assert _ids(got, "top_four") == {"mercedes", "ferrari", "mclaren", "red-bull"}
    assert _ids(got, "close_rivals") == {"racing-bulls", "alpine", "audi"}
    assert _ids(got, "close_rivals") | _ids(got, "other_midfield") == {
        "racing-bulls", "alpine", "audi", "williams", "aston-martin", "cadillac"}
    assert _ids(got, "haas") == {"haas"}


def test_ac6_standings_totals_after_round_12(engine):
    got = standings_tie_out(engine).set_index("constructor_id")["standings_points"]
    expected = {
        "haas": 21,
        "racing-bulls": 66, "alpine": 63, "audi": 16,
        "williams": 11, "aston-martin": 3, "cadillac": 0,
        "mercedes": 425, "ferrari": 338, "mclaren": 263, "red-bull": 186,
    }
    assert {team: float(got[team]) for team in expected} == {
        team: float(v) for team, v in expected.items()}


def test_ac6_grand_prix_plus_sprint_equals_standings_for_every_team(engine):
    got = standings_tie_out(engine)
    assert len(got) > 0
    total = got["grand_prix_points"].astype(float) + got["sprint_points"].astype(float)
    assert (total == got["standings_points"].astype(float)).all()


def test_ac25_2026_gap_is_7_30_fourth_widest_of_21(engine):
    got = front_to_close_rivals_gap(engine).set_index("year")
    assert len(got) == 21
    assert round(float(got.loc[2026, "gap"]), 2) == 7.30
    assert int(got.loc[2026, "rank"]) == 4
    for year, gap in {2024: 9.03, 2007: 7.63, 2011: 7.43}.items():
        assert round(float(got.loc[year, "gap"]), 2) == gap
    ahead = got.loc[got["rank"] < 4].sort_values("rank")
    assert list(ahead.index) == [2024, 2007, 2011]


# --- AC-7: every round, groups and totals follow the standings ------------

@pytest.mark.parametrize("rnd", range(1, 13))
def test_ac7_groups_and_totals_equal_standings_after_each_round(engine, rnd):
    """For each "Through round" value, the groups and standings totals equal
    race_constructor_standing after that round."""
    standing = read_sql(engine, f"""
        SELECT "constructor_id", "position_number", "points"::float8 AS points
        FROM "race_constructor_standing" WHERE "race_id" = {RACE_AT_ROUND}""",
        {"rnd": rnd}).set_index("constructor_id")
    groups = comparison_groups(engine, through_round=rnd).set_index("constructor_id")
    assert (groups["position_number"] == standing["position_number"].reindex(groups.index)).all()
    rest = standing.drop(index="haas")
    assert _ids(groups.reset_index(), "top_four") == set(rest.index[rest["position_number"] <= 4])
    assert _ids(groups.reset_index(), "close_rivals") == set(rest.index[rest["position_number"].between(5, 8)])
    totals = standings_tie_out(engine, through_round=rnd).set_index("constructor_id")["standings_points"]
    assert (totals.astype(float) == standing["points"].reindex(totals.index)).all()
