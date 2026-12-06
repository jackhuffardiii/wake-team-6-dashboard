"""The data layer: one function for each figure the dashboard shows.

Each function takes the database engine and returns a small DataFrame. The
heavy work (joining, filtering, adding up) happens in SQL on the server, so
only the finished numbers travel to the app. Queries on the course server
stop after 30 seconds; aggregating in SQL keeps them well under that.

The screens in streamlit_app.py call these functions; the tests in tests/
call the same functions and check their answers against the database.

Add one function here for each figure your spec defines.
"""

import pandas as pd
import sqlalchemy
from sqlalchemy import text


def read_sql(engine: sqlalchemy.Engine, sql: str, params: dict | None = None) -> pd.DataFrame:
    """Run one read-only query and hand back the rows.

    Values from filters go in `params` (written `:name` in the SQL), never
    pasted into the SQL text.
    """
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def about(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """What this database is, in one row. Every course database has it."""
    return read_sql(engine, "SELECT display_name, description, granularity FROM meta.about")


# The latest 2026 round that has results. `race` lists all 23 rounds of 2026
# but only some have results, so "latest" means the last round with result rows.
LATEST_RACE_ID = """(
    SELECT r."id" FROM "race" r
    WHERE r."year" = 2026
      AND EXISTS (SELECT 1 FROM "race_result" x WHERE x."race_id" = r."id")
    ORDER BY r."round" DESC LIMIT 1)"""


# Constructors with at least one 2026 start (not DNQ, DNPQ, DNS, DNP or EX).
STARTERS = """starters AS (
            SELECT DISTINCT rr."constructor_id"
            FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
            WHERE r."year" = 2026
              AND rr."position_text" NOT IN ('DNQ','DNPQ','DNS','DNP','EX')
        )"""


def comparison_groups(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """Who is in each comparison group after the latest 2026 round with results.

    One row per constructor with a 2026 start. Columns: `constructor_id`,
    `position_number` (championship position after that round) and `group`,
    one of `top_four`, `haas`, `close_rivals` or `other_midfield`. The
    midfield is `close_rivals` plus `other_midfield`; Haas is never in a group
    but its own. Positions come from `race_constructor_standing`.

    Haas is labelled `haas` whatever its position, even inside the top four.
    A starter with no standings row at that round has no position and falls
    into `other_midfield`; this does not happen after round 12.
    """
    return read_sql(engine, f"""
        WITH {STARTERS}
        SELECT st."constructor_id", s."position_number",
               CASE WHEN st."constructor_id" = 'haas' THEN 'haas'
                    WHEN s."position_number" <= 4 THEN 'top_four'
                    WHEN s."position_number" BETWEEN 5 AND 8 THEN 'close_rivals'
                    ELSE 'other_midfield' END AS "group"
        FROM starters st
        LEFT JOIN "race_constructor_standing" s
               ON s."constructor_id" = st."constructor_id"
              AND s."race_id" = {LATEST_RACE_ID}
        ORDER BY s."position_number" NULLS LAST, st."constructor_id"
    """)


def standings_tie_out(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """Each team's points three ways, after the latest 2026 round with results.

    One row per constructor with a 2026 start. Columns: `constructor_id`,
    `grand_prix_points` (sum of `race_result.points`), `sprint_points` (sum of
    `sprint_race_result.points`) and `standings_points` (the official total
    from `race_constructor_standing`). The first two add up to the third.
    """
    return read_sql(engine, f"""
        WITH {STARTERS},
        gp AS (
            SELECT rr."constructor_id", SUM(COALESCE(rr."points", 0)) AS pts
            FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
            WHERE r."year" = 2026 GROUP BY rr."constructor_id"
        ),
        sp AS (
            SELECT x."constructor_id", SUM(COALESCE(x."points", 0)) AS pts
            FROM "sprint_race_result" x JOIN "race" r ON r."id" = x."race_id"
            WHERE r."year" = 2026 GROUP BY x."constructor_id"
        )
        SELECT st."constructor_id",
               COALESCE(gp.pts, 0) AS grand_prix_points,
               COALESCE(sp.pts, 0) AS sprint_points,
               s."points" AS standings_points
        FROM starters st
        LEFT JOIN gp ON gp."constructor_id" = st."constructor_id"
        LEFT JOIN sp ON sp."constructor_id" = st."constructor_id"
        LEFT JOIN "race_constructor_standing" s
               ON s."constructor_id" = st."constructor_id"
              AND s."race_id" = {LATEST_RACE_ID}
        ORDER BY s."points" DESC NULLS LAST, st."constructor_id"
    """)


def front_to_close_rivals_gap(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """How far the front is from the close rivals, season by season.

    One row per season from 2006 to 2026. Columns: `year`, `gap` (average
    standings points of positions 1 to 4 divided by the average of positions 5
    to 8, a ratio) and `rank` (1 = widest gap). 2006 to 2025 read
    `season_constructor_standing`; 2026 reads `race_constructor_standing`
    after the latest round with results.
    """
    return read_sql(engine, f"""
        WITH rows AS (
            SELECT "year", "position_number", "points"
            FROM "season_constructor_standing"
            WHERE "year" BETWEEN 2006 AND 2025 AND "position_number" IS NOT NULL
            UNION ALL
            SELECT 2026, s."position_number", s."points"
            FROM "race_constructor_standing" s
            WHERE s."race_id" = {LATEST_RACE_ID} AND s."position_number" IS NOT NULL
        ),
        gaps AS (
            SELECT "year",
                   AVG("points") FILTER (WHERE "position_number" <= 4)
                 / AVG("points") FILTER (WHERE "position_number" BETWEEN 5 AND 8) AS gap
            FROM rows GROUP BY "year"
        )
        SELECT "year", gap, RANK() OVER (ORDER BY gap DESC) AS "rank"
        FROM gaps ORDER BY "year"
    """)


def points_per_start(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """Grand Prix points per start for each comparison group, 2026 so far.

    One row per group: `haas`, `close_rivals`, `midfield` (the close rivals
    plus the rest of the midfield) and `top_four`. Columns: `group`, `starts`,
    `points` (sum of `COALESCE(race_result.points, 0)`) and `points_per_start`
    (unrounded). Pooled across the group's cars, each start counted once.
    """
    raise NotImplementedError("Issue #18")


def expected_points_by_grid(engine: sqlalchemy.Engine, first_year: int = 2026) -> pd.DataFrame:
    """Expected points by grid slot: the grid-slot curve.

    One row per grid position. Columns: `grid_position`, `starts` and
    `expected_points` (mean Grand Prix points of every team's starts from that
    slot, unrounded). Starts with no grid position are left out. The curve is
    built from `first_year` to 2026 (2026 alone, 2025, or 2022), over the
    season-so-far rounds of 2026 and every race of the earlier years.
    """
    raise NotImplementedError("Issue #18")


def starting_position_cost(engine: sqlalchemy.Engine, first_year: int = 2026) -> pd.DataFrame:
    """Points per start Haas loses to where it starts on the grid.

    One row per comparison group: `close_rivals`, `midfield` and `top_four`.
    Columns: `group`, `group_expected` (the group's mean expected points from
    its grid slots), `haas_expected` and `cost` (group minus Haas, unrounded),
    over 2026 starts that have a grid position, with the curve from
    `first_year` (see `expected_points_by_grid`).
    """
    raise NotImplementedError("Issue #18")


def finishing_cost(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """Points per start Haas loses by finishing less often than the group.

    One row per comparison group: `close_rivals` and `midfield`. Columns:
    `group`, `finishing_rate` (classified starts over starts),
    `haas_finishing_rate`, `haas_points_per_classified_start` and `cost`
    (the group's rate minus Haas's, times Haas's points per classified start,
    unrounded). A negative cost means Haas finishes more often than the group.
    """
    raise NotImplementedError("Issue #18")


def points_gap_split(engine: sqlalchemy.Engine, first_year: int = 2026) -> pd.DataFrame:
    """The points-per-start gap to each group and its three parts.

    One row per comparison group: `close_rivals`, `midfield` and `top_four`.
    Columns: `group`, `gap` (group points per start minus Haas's),
    `starting_position_cost`, `finishing_cost` and `race_pace_cost` (the gap
    minus the other two, "race pace and everything else"), all unrounded. The
    top four row has only `gap` and `starting_position_cost`; its two other
    parts are null, because only the close rivals and the midfield are split.
    `first_year` picks the grid-slot curve, as in `starting_position_cost`.
    """
    raise NotImplementedError("Issue #18")
