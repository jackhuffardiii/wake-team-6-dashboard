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


# The "Through round" slider (Issue #27): every figure on screens 1 to 3 reads
# 2026 up to round `:through_round`. A null value means every round with
# results, so each function's default (`through_round=None`) is the latest round.
THROUGH_ROUND = 'r."round" <= COALESCE(CAST(:through_round AS int), r."round")'


def rounds_with_results(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """The 2026 rounds that have results, for the "Through round" slider.

    One row per round, in order. Columns: `round`, `grand_prix` (the event's
    short name, e.g. "Monaco GP") and `date`. The last row is the slider's top
    end and default.
    """
    return read_sql(engine, """
        SELECT r."round", gp."short_name" AS grand_prix, r."date"
        FROM "race" r JOIN "grand_prix" gp ON gp."id" = r."grand_prix_id"
        WHERE r."year" = 2026
          AND EXISTS (SELECT 1 FROM "race_result" x WHERE x."race_id" = r."id")
        ORDER BY r."round"
    """)


# The latest 2026 round that has results, up to the chosen round. `race` lists
# all 23 rounds of 2026 but only some have results, so "latest" means the last
# round with result rows.
LATEST_RACE_ID = f"""(
    SELECT r."id" FROM "race" r
    WHERE r."year" = 2026 AND {THROUGH_ROUND}
      AND EXISTS (SELECT 1 FROM "race_result" x WHERE x."race_id" = r."id")
    ORDER BY r."round" DESC LIMIT 1)"""


# Constructors with at least one 2026 start (not DNQ, DNPQ, DNS, DNP or EX).
STARTERS = f"""starters AS (
            SELECT DISTINCT rr."constructor_id"
            FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
            WHERE r."year" = 2026 AND {THROUGH_ROUND}
              AND rr."position_text" NOT IN ('DNQ','DNPQ','DNS','DNP','EX')
        )"""


# Each 2026 starter's comparison group (needs STARTERS in the same WITH).
COMPARISON_GROUPS = f"""cg AS (
            SELECT st."constructor_id", s."position_number",
                   CASE WHEN st."constructor_id" = 'haas' THEN 'haas'
                        WHEN s."position_number" <= 4 THEN 'top_four'
                        WHEN s."position_number" BETWEEN 5 AND 8 THEN 'close_rivals'
                        ELSE 'other_midfield' END AS "group"
            FROM starters st
            LEFT JOIN "race_constructor_standing" s
                   ON s."constructor_id" = st."constructor_id"
                  AND s."race_id" = {LATEST_RACE_ID}
        )"""


def comparison_groups(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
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
        WITH {STARTERS}, {COMPARISON_GROUPS}
        SELECT "constructor_id", "position_number", "group"
        FROM cg
        ORDER BY "position_number" NULLS LAST, "constructor_id"
    """, {"through_round": through_round})


def standings_tie_out(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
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
            WHERE r."year" = 2026 AND {THROUGH_ROUND} GROUP BY rr."constructor_id"
        ),
        sp AS (
            SELECT x."constructor_id", SUM(COALESCE(x."points", 0)) AS pts
            FROM "sprint_race_result" x JOIN "race" r ON r."id" = x."race_id"
            WHERE r."year" = 2026 AND {THROUGH_ROUND} GROUP BY x."constructor_id"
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
    """, {"through_round": through_round})


def constructor_names(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """The display name of every constructor with a 2026 start.

    Columns: `constructor_id` and `name`, as written in the `constructor` table.
    """
    return read_sql(engine, f"""
        WITH {STARTERS}
        SELECT c."id" AS constructor_id, c."name"
        FROM "constructor" c JOIN starters st ON st."constructor_id" = c."id"
        ORDER BY c."id"
    """, {"through_round": through_round})


def front_to_close_rivals_gap(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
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
    """, {"through_round": through_round})


# Shared building blocks for the points-per-start figures. The four sets Haas
# is compared with (the midfield includes the close rivals), every 2026 start
# tagged with its set, and the grid-slot curve from `:first_year` to 2026.
_NOT_A_START = "('DNQ','DNPQ','DNS','DNP','EX')"

GAP_CTES = f"""{STARTERS}, {COMPARISON_GROUPS},
        members AS (
            SELECT "constructor_id", "group" FROM cg
            WHERE "group" IN ('haas', 'close_rivals', 'top_four')
            UNION ALL
            SELECT "constructor_id", 'midfield' FROM cg
            WHERE "group" IN ('close_rivals', 'other_midfield')
        ),
        set_starts AS (
            SELECT m."group", rr."grid_position_number" AS grid,
                   COALESCE(rr."points", 0)::float8 AS pts,
                   (rr."position_number" IS NOT NULL) AS classified
            FROM members m
            JOIN "race_result" rr ON rr."constructor_id" = m."constructor_id"
            JOIN "race" r ON r."id" = rr."race_id"
            WHERE r."year" = 2026 AND {THROUGH_ROUND}
              AND rr."position_text" NOT IN {_NOT_A_START}
        ),
        curve AS (
            SELECT rr."grid_position_number" AS grid, COUNT(*) AS starts,
                   AVG(COALESCE(rr."points", 0))::float8 AS expected_points
            FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
            WHERE r."year" BETWEEN :first_year AND 2026
              AND (r."year" < 2026 OR {THROUGH_ROUND})
              AND rr."grid_position_number" IS NOT NULL
              AND rr."position_text" NOT IN {_NOT_A_START}
            GROUP BY rr."grid_position_number"
        )"""


def _group_order(column: str = '"group"') -> str:
    """SQL that sorts groups Haas, close rivals, midfield, top four."""
    return (f"CASE {column} WHEN 'haas' THEN 1 WHEN 'close_rivals' THEN 2 "
            f"WHEN 'midfield' THEN 3 ELSE 4 END")


def points_per_start(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Grand Prix points per start for each comparison group, 2026 so far.

    One row per group: `haas`, `close_rivals`, `midfield` (the close rivals
    plus the rest of the midfield) and `top_four`. Columns: `group`, `starts`,
    `points` (sum of `COALESCE(race_result.points, 0)`) and `points_per_start`
    (unrounded). Pooled across the group's cars, each start counted once.
    """
    return read_sql(engine, f"""
        WITH {GAP_CTES}
        SELECT "group", COUNT(*) AS starts, SUM(pts) AS points,
               SUM(pts) / COUNT(*) AS points_per_start
        FROM set_starts GROUP BY "group" ORDER BY {_group_order()}
    """, {"first_year": 2026, "through_round": through_round})


# The 2026 grid-slot curve needs this many rounds of results; below it each slot has too few
# starts (with one race, expected points equal the points actually scored) - spec AC-33.
CURVE_MIN_ROUNDS = 5


def expected_points_by_grid(engine: sqlalchemy.Engine, first_year: int = 2026, through_round: int | None = None) -> pd.DataFrame:
    """Expected points by grid slot: the grid-slot curve.

    One row per grid position. Columns: `grid_position`, `starts` and
    `expected_points` (mean Grand Prix points of every team's starts from that
    slot, unrounded). Starts with no grid position are left out. The curve is
    built from `first_year` to 2026 (2026 alone, 2025, or 2022), over the
    season-so-far rounds of 2026 and every race of the earlier years.
    """
    return read_sql(engine, f"""
        WITH {GAP_CTES}
        SELECT grid AS grid_position, starts, expected_points
        FROM curve ORDER BY grid
    """, {"first_year": first_year, "through_round": through_round})


def starting_position_cost(engine: sqlalchemy.Engine, first_year: int = 2026, through_round: int | None = None) -> pd.DataFrame:
    """Points per start Haas loses to where it starts on the grid.

    One row per comparison group: `close_rivals`, `midfield` and `top_four`.
    Columns: `group`, `group_expected` (the group's mean expected points from
    its grid slots), `haas_expected` and `cost` (group minus Haas, unrounded),
    over 2026 starts that have a grid position, with the curve from
    `first_year` (see `expected_points_by_grid`).
    """
    return read_sql(engine, f"""
        WITH {GAP_CTES},
        expected AS (
            SELECT ss."group", AVG(c.expected_points) AS expected
            FROM set_starts ss JOIN curve c ON c.grid = ss.grid
            GROUP BY ss."group"
        )
        SELECT e."group", e.expected AS group_expected, h.expected AS haas_expected,
               e.expected - h.expected AS cost
        FROM expected e
        CROSS JOIN (SELECT expected FROM expected WHERE "group" = 'haas') h
        WHERE e."group" <> 'haas'
        ORDER BY {_group_order('e."group"')}
    """, {"first_year": first_year, "through_round": through_round})


def finishing_cost(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Points per start Haas loses by finishing less often than the group.

    One row per comparison group: `close_rivals` and `midfield`. Columns:
    `group`, `finishing_rate` (classified starts over starts),
    `haas_finishing_rate`, `haas_points_per_classified_start` and `cost`
    (the group's rate minus Haas's, times Haas's points per classified start,
    unrounded). A negative cost means Haas finishes more often than the group.
    """
    return read_sql(engine, f"""
        WITH {GAP_CTES},
        rates AS (
            SELECT "group", AVG(classified::int)::float8 AS rate,
                   SUM(pts) / NULLIF(COUNT(*) FILTER (WHERE classified), 0) AS points_per_classified
            FROM set_starts GROUP BY "group"
        )
        SELECT g."group", g.rate AS finishing_rate, h.rate AS haas_finishing_rate,
               h.points_per_classified AS haas_points_per_classified_start,
               (g.rate - h.rate) * h.points_per_classified AS cost
        FROM rates g
        CROSS JOIN (SELECT rate, points_per_classified FROM rates WHERE "group" = 'haas') h
        WHERE g."group" IN ('close_rivals', 'midfield')
        ORDER BY {_group_order('g."group"')}
    """, {"first_year": 2026, "through_round": through_round})


def finishing_cost_by_cause(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Finishing cost split by how each non-finish ended (spec AC-28).

    One row per comparison group (`close_rivals`, `midfield`) and cause:
    `breakdowns` (a mechanical failure), `crashes` (an incident reason) and
    `no_reason` (not classified, no `reason_retired`). `cost` is Haas's share
    of starts ending that way minus the group's, times Haas's points per
    classified start, unrounded; the three add up to `finishing_cost`.
    """
    return read_sql(engine, f"""
        WITH {GAP_CTES},
        ended AS (
            SELECT m."group", COALESCE(rr."points", 0)::float8 AS pts,
                   rr."position_number" IS NOT NULL AS classified,
                   rr."position_number" IS NULL AND rr."reason_retired" IS NOT NULL
                       AND rr."reason_retired" NOT IN {_INCIDENT_REASONS} AS breakdowns,
                   rr."position_number" IS NULL
                       AND rr."reason_retired" IN {_INCIDENT_REASONS} AS crashes,
                   rr."position_number" IS NULL AND rr."reason_retired" IS NULL AS no_reason
            FROM members m
            JOIN "race_result" rr ON rr."constructor_id" = m."constructor_id"
            JOIN "race" r ON r."id" = rr."race_id"
            WHERE r."year" = 2026 AND {THROUGH_ROUND}
              AND rr."position_text" NOT IN {_NOT_A_START}
        ),
        shares AS (
            -- A null reason makes "IN incident reasons" null, not false; count it as no.
            SELECT "group", cause, AVG(COALESCE(hit, FALSE)::int)::float8 AS share
            FROM ended, LATERAL (VALUES ('breakdowns', breakdowns), ('crashes', crashes),
                                        ('no_reason', no_reason)) AS c(cause, hit)
            GROUP BY "group", cause
        ),
        haas AS (
            SELECT SUM(pts) / NULLIF(COUNT(*) FILTER (WHERE classified), 0) AS per_classified
            FROM ended WHERE "group" = 'haas'
        )
        SELECT g."group", g.cause, (h_share.share - g.share) * haas.per_classified AS cost
        FROM shares g
        JOIN shares h_share ON h_share."group" = 'haas' AND h_share.cause = g.cause
        CROSS JOIN haas
        WHERE g."group" IN ('close_rivals', 'midfield')
        ORDER BY {_group_order('g."group"')}, g.cause
    """, {"first_year": 2026, "through_round": through_round})


def points_gap_split(engine: sqlalchemy.Engine, first_year: int = 2026, through_round: int | None = None) -> pd.DataFrame:
    """The points-per-start gap to each group and its three parts.

    One row per comparison group: `close_rivals`, `midfield` and `top_four`.
    Columns: `group`, `gap` (group points per start minus Haas's),
    `starting_position_cost`, `finishing_cost` and `race_pace_cost` (the gap
    minus the other two, "race pace and everything else"), all unrounded. The
    top four row has only `gap` and `starting_position_cost`; its two other
    parts are null, because only the close rivals and the midfield are split.
    `first_year` picks the grid-slot curve, as in `starting_position_cost`.
    """
    pps = points_per_start(engine, through_round).set_index("group")["points_per_start"].astype(float)
    split = pd.DataFrame({"group": ["close_rivals", "midfield", "top_four"]})
    split["gap"] = split["group"].map(pps - pps["haas"])
    start = starting_position_cost(engine, first_year, through_round).set_index("group")["cost"]
    finish = finishing_cost(engine, through_round).set_index("group")["cost"]
    split["starting_position_cost"] = split["group"].map(start).astype(float)
    split["finishing_cost"] = split["group"].map(finish).astype(float)
    split["race_pace_cost"] = (
        split["gap"] - split["starting_position_cost"] - split["finishing_cost"])
    return split


# ---------------------------------------------------------------------------
# Screen 1, one-lap speed, race pace and finishing by group (Issue #17).
# Each function returns one row per group, in the order `haas`,
# `close_rivals`, `midfield`, `top_four`, for the 2026 rounds with results.
# Group figures are pooled across the group's cars, never an average of team
# averages.
# ---------------------------------------------------------------------------

# Which constructors sit in each group (the midfield holds the close rivals
# too), and the 2026 rounds that have results ("season so far").
GROUP_MEMBERS_CTES = f"""{STARTERS}, {COMPARISON_GROUPS},
        members AS (
            SELECT "constructor_id", "group" FROM cg
            WHERE "group" IN ('haas', 'close_rivals', 'top_four')
            UNION ALL
            SELECT "constructor_id", 'midfield' FROM cg
            WHERE "group" IN ('close_rivals', 'other_midfield')
        ),
        season_races AS (
            SELECT r."id" FROM "race" r
            WHERE r."year" = 2026 AND {THROUGH_ROUND}
              AND EXISTS (SELECT 1 FROM "race_result" x WHERE x."race_id" = r."id")
        )"""


def _gap_by_group(engine: sqlalchemy.Engine, table: str, column: str, count_name: str, through_round: int | None = None) -> pd.DataFrame:
    """Mean seconds behind the fastest car of the same race, per group.

    `table` is a trusted session view (never viewer input). The fastest time is
    taken over every car in the race, then each group's cars are averaged.
    """
    return read_sql(engine, f"""
        WITH {GROUP_MEMBERS_CTES},
        times AS (
            SELECT t."race_id", t."constructor_id", t."{column}"::float8 AS ms,
                   MIN(t."{column}") OVER (PARTITION BY t."race_id")::float8 AS best_ms
            FROM "{table}" t
            WHERE t."race_id" IN (SELECT "id" FROM season_races)
              AND t."{column}" IS NOT NULL
        )
        SELECT m."group", COUNT(*) AS {count_name},
               AVG((x.ms - x.best_ms) / 1000) AS gap_seconds
        FROM times x JOIN members m ON m."constructor_id" = x."constructor_id"
        GROUP BY m."group" ORDER BY {_group_order('m."group"')}
    """, {"through_round": through_round})


def _starts_by_group(engine: sqlalchemy.Engine, select: str, through_round: int | None = None) -> pd.DataFrame:
    """Aggregate every 2026 start (not DNQ, DNPQ, DNS, DNP or EX) by group.

    `select` is a trusted SQL fragment of aggregates over `rr`, the start row.
    """
    return read_sql(engine, f"""
        WITH {GROUP_MEMBERS_CTES}
        SELECT m."group", {select}
        FROM members m
        JOIN "race_result" rr ON rr."constructor_id" = m."constructor_id"
        WHERE rr."race_id" IN (SELECT "id" FROM season_races)
          AND rr."position_text" NOT IN {_NOT_A_START}
        GROUP BY m."group" ORDER BY {_group_order('m."group"')}
    """, {"through_round": through_round})


def average_qualifying_position(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Average qualifying position for each comparison group, 2026 so far.

    Columns: `group`, `cars` (qualifying rows counted) and `average_position`
    (mean of `qualifying_result.position_number`, unrounded), pooled across
    the group's cars.
    """
    return read_sql(engine, f"""
        WITH {GROUP_MEMBERS_CTES}
        SELECT m."group", COUNT(*) AS cars,
               AVG(q."position_number")::float8 AS average_position
        FROM members m
        JOIN "qualifying_result" q ON q."constructor_id" = m."constructor_id"
        WHERE q."race_id" IN (SELECT "id" FROM season_races)
          AND q."position_number" IS NOT NULL
        GROUP BY m."group" ORDER BY {_group_order('m."group"')}
    """, {"through_round": through_round})


def team_average_qualifying_position(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Every 2026 team's average qualifying position, best first.

    Columns: `constructor_id`, `name`, `cars` (qualifying rows counted) and
    `average_position` (mean of `qualifying_result.position_number` over the
    team's cars, unrounded). Ties are broken by `constructor_id`.
    """
    return read_sql(engine, f"""
        SELECT q."constructor_id", c."name", COUNT(*) AS cars,
               AVG(q."position_number")::float8 AS average_position
        FROM "qualifying_result" q
        JOIN "race" r ON r."id" = q."race_id"
        JOIN "constructor" c ON c."id" = q."constructor_id"
        WHERE r."year" = 2026 AND {THROUGH_ROUND} AND q."position_number" IS NOT NULL
        GROUP BY q."constructor_id", c."name"
        ORDER BY average_position, q."constructor_id"
    """, {"through_round": through_round})


def q1_gap_to_fastest(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Q1 gap to the fastest car, in seconds, for each comparison group.

    Per race, each car's `q1_millis` minus the fastest `q1_millis` of any car
    in that race, divided by 1,000; then the mean across the group's cars
    with a Q1 time. Columns: `group`, `cars` and `gap_seconds` (unrounded).
    """
    return _gap_by_group(engine, "qualifying_result", "q1_millis", "cars", through_round)


def q1_gap_worth(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """What Haas's Q1 gap to its close rivals is worth in grid places and points.

    Counterfactual: take the gap (`q1_gap_to_fastest`, Haas minus the close
    rivals) off every Haas Q1 lap, leave the other cars' times as they are,
    and count the cars Haas would then pass in that race. Each Haas
    qualifying position moves up by those places (never above 1st), and the
    2026 grid-slot curve (`expected_points_by_grid`, screen 1's) turns the old
    and new slots into points. One row. Columns: `gap_seconds`, `car_races`
    (Haas cars with a Q1 time and a qualifying position), `places` and
    `points` (means per car-race, unrounded).
    """
    gap = q1_gap_to_fastest(engine, through_round).set_index("group")["gap_seconds"]
    shift = float(gap["haas"] - gap["close_rivals"])
    cars = read_sql(engine, f"""
        WITH q AS (
            SELECT q."race_id", q."constructor_id", q."q1_millis"::float8 AS ms, q."position_number"
            FROM "qualifying_result" q JOIN "race" r ON r."id" = q."race_id"
            WHERE r."year" = 2026 AND {THROUGH_ROUND} AND q."q1_millis" IS NOT NULL
        )
        SELECT h."position_number" AS position,
               (SELECT COUNT(*) FROM q o WHERE o."race_id" = h."race_id" AND o.ms < h.ms)
             - (SELECT COUNT(*) FROM q o WHERE o."race_id" = h."race_id" AND o.ms < h.ms - :shift_ms) AS places
        FROM q h
        WHERE h."constructor_id" = 'haas' AND h."position_number" IS NOT NULL
    """, {"through_round": through_round, "shift_ms": shift * 1000})
    curve = expected_points_by_grid(engine, 2026, through_round).set_index("grid_position")["expected_points"]
    new = (cars["position"] - cars["places"]).clip(lower=1)
    return pd.DataFrame([{"gap_seconds": shift, "car_races": len(cars),
                          "places": float(cars["places"].mean()),
                          "points": float((new.map(curve) - cars["position"].map(curve)).mean())}])


def average_finishing_position(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Average finishing position in classified starts, for each group.

    Columns: `group`, `starts` (classified starts counted) and
    `average_position` (mean of `race_result.position_number`, unrounded).
    """
    return _starts_by_group(engine, """
        COUNT(rr."position_number") AS starts,
        AVG(rr."position_number")::float8 AS average_position""", through_round)


def average_places_gained(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Average places gained from the grid in classified starts, for each group.

    Columns: `group`, `starts` (classified starts counted) and
    `average_places_gained` (mean of `race_result.positions_gained`,
    unrounded).
    """
    return _starts_by_group(engine, """
        COUNT(rr."position_number") AS starts,
        AVG(rr."positions_gained") FILTER (WHERE rr."position_number" IS NOT NULL)::float8
            AS average_places_gained""", through_round)


def finishing_rate(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Finishing rate for each group: classified starts over starts.

    Columns: `group`, `starts`, `classified` and `finishing_rate` (a share
    between 0 and 1, unrounded).
    """
    return _starts_by_group(engine, """
        COUNT(*) AS starts,
        COUNT(rr."position_number") AS classified,
        COUNT(rr."position_number")::float8 / COUNT(*) AS finishing_rate""", through_round)


def fastest_lap_gap(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Fastest race lap gap to the quickest car, in seconds, for each group.

    Per race, each car's fastest race lap (`fastest_lap.time_millis`) minus
    the fastest lap anyone set in that race, divided by 1,000; then the mean
    across the group's cars with a recorded lap. One lap per driver per race.
    Columns: `group`, `laps` (laps counted) and `gap_seconds` (unrounded).
    """
    return _gap_by_group(engine, "fastest_lap", "time_millis", "laps", through_round)


# ---------------------------------------------------------------------------
# Screen 2: reliability (Issue #19)
# ---------------------------------------------------------------------------

# An incident is a crash; any other reason for not being classified is
# mechanical. A DNS (did not start) with a reason counts as a failure too.
_INCIDENT_REASONS = "('Accident','Collision','Collision damage','Car damaged')"
_NOT_AN_ENTRY = "('DNQ','DNPQ','DNP','EX')"

RELIABILITY_RATES_SELECT = """
        COUNT(*) AS entries,
        COUNT(*) FILTER (WHERE mechanical) AS mechanical_failures,
        COUNT(*) FILTER (WHERE mechanical)::float8 / COUNT(*) AS mechanical_failure_rate,
        COUNT(*) FILTER (WHERE incident) AS incidents,
        COUNT(*) FILTER (WHERE incident)::float8 / COUNT(*) AS incident_rate"""

POINTS_LOST_SELECT = """
        COUNT(*) AS entries,
        COUNT(*) FILTER (WHERE mechanical) AS mechanical_failures,
        COALESCE(SUM(expected) FILTER (WHERE mechanical), 0)::float8 AS points_lost,
        COALESCE(SUM(expected) FILTER (WHERE mechanical), 0)::float8 / COUNT(*)
            AS points_lost_per_entry"""


def _reliability_by_group(engine: sqlalchemy.Engine, select: str, through_round: int | None = None) -> pd.DataFrame:
    """Aggregate every 2026 entry (a start or a DNS) by group.

    `select` is a trusted SQL fragment of aggregates over `entry`, which has
    `mechanical` and `incident` flags and `expected` (the grid-slot curve's
    points for the entry's grid slot, 0 when it has no grid slot).
    """
    return read_sql(engine, f"""
        WITH {GAP_CTES},
        entry AS (
            SELECT m."group",
                   rr."position_number" IS NULL AND rr."reason_retired" IS NOT NULL
                       AND rr."reason_retired" IN {_INCIDENT_REASONS} AS incident,
                   rr."position_number" IS NULL AND rr."reason_retired" IS NOT NULL
                       AND rr."reason_retired" NOT IN {_INCIDENT_REASONS} AS mechanical,
                   COALESCE(c.expected_points, 0) AS expected
            FROM members m
            JOIN "race_result" rr ON rr."constructor_id" = m."constructor_id"
            JOIN "race" r ON r."id" = rr."race_id"
            LEFT JOIN curve c ON c.grid = rr."grid_position_number"
            WHERE r."year" = 2026 AND {THROUGH_ROUND}
              AND rr."position_text" NOT IN {_NOT_AN_ENTRY}
        )
        SELECT "group", {select}
        FROM entry GROUP BY "group" ORDER BY {_group_order()}
    """, {"first_year": 2026, "through_round": through_round})


def reliability_rates(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Mechanical failure rate and incident rate per comparison group, 2026 so far.

    One row per group: `haas`, `close_rivals`, `midfield` (the close rivals
    plus the rest of the midfield) and `top_four`. Columns: `group`, `entries`
    (starts plus DNS rows), `mechanical_failures` (entries not classified whose
    `reason_retired` is not null and not an incident reason),
    `mechanical_failure_rate`, `incidents` (entries not classified whose
    `reason_retired` is Accident, Collision, Collision damage or Car damaged)
    and `incident_rate`. Rates are unrounded fractions of entries.
    """
    return _reliability_by_group(engine, RELIABILITY_RATES_SELECT, through_round)


def points_lost_to_failures(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Estimated Grand Prix points lost to mechanical failures, per entry.

    One row per group, same groups and order as `reliability_rates`. Columns:
    `group`, `entries`, `mechanical_failures`, `points_lost` (the sum, over
    each mechanical failure, of the 2026 expected points from its grid slot;
    a failure with no grid position counts as 0) and `points_lost_per_entry`
    (`points_lost` divided by `entries`, unrounded). The grid-slot curve is
    the one in `expected_points_by_grid` built from 2026 alone.
    """
    return _reliability_by_group(engine, POINTS_LOST_SELECT, through_round)


# ---- Screen 3: pit lane (Issue #20) ----------------------------------------

def _season_mean(by_race: pd.DataFrame) -> pd.DataFrame:
    """Mean of `gap_seconds` per group over the races in `by_race`, close rivals, midfield, top four."""
    order = ["close_rivals", "midfield", "top_four"]
    out = by_race.groupby("group")["gap_seconds"].agg(["size", "mean"]).reindex(order)
    return (out.rename(columns={"size": "races", "mean": "gap_seconds"})
            .reset_index())


def pit_stop_gap_by_race(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Haas's per-stop gap in each 2026 race so far, against each comparison group.

    One row per race and comparison group (`close_rivals`, `midfield`,
    `top_four`), only for races where both Haas and the group made a stop.
    Columns: `race_id`, `round`, `group`, `haas_median_seconds`,
    `group_median_seconds` and `gap_seconds` (Haas's median `pit_stop.time_millis`
    minus the group's, divided by 1,000; positive means Haas is slower).
    Ordered by round, then close rivals, midfield, top four.
    """
    return read_sql(engine, f"""
        WITH {GROUP_MEMBERS_CTES},
        med AS (
            SELECT ps."race_id", m."group",
                   percentile_cont(0.5) WITHIN GROUP (ORDER BY ps."time_millis"::float8) AS median_ms
            FROM "pit_stop" ps
            JOIN members m ON m."constructor_id" = ps."constructor_id"
            WHERE ps."race_id" IN (SELECT "id" FROM season_races)
              AND ps."time_millis" IS NOT NULL
            GROUP BY ps."race_id", m."group"
        )
        SELECT r."id" AS race_id, r."round", g."group",
               h.median_ms / 1000 AS haas_median_seconds,
               g.median_ms / 1000 AS group_median_seconds,
               (h.median_ms - g.median_ms) / 1000 AS gap_seconds
        FROM med h
        JOIN med g ON g."race_id" = h."race_id" AND g."group" <> 'haas'
        JOIN "race" r ON r."id" = h."race_id"
        WHERE h."group" = 'haas'
        ORDER BY r."round", {_group_order('g."group"')}
    """, {"through_round": through_round})


def pit_stop_gap_season(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """The season mean of `pit_stop_gap_by_race`, one row per comparison group.

    Columns: `group` (`close_rivals`, `midfield`, `top_four`), `races` (races
    in the mean) and `gap_seconds` (mean of the per-race gaps, unrounded).
    """
    return _season_mean(pit_stop_gap_by_race(engine, through_round))


def pit_stop_time_season(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Each group's typical stop: the mean of its per-race median stop, in seconds.

    Built from `pit_stop_gap_by_race`, so each comparison group covers the
    races where both it and Haas stopped, and Haas covers every race where it
    stopped. When every group stopped in all of Haas's races (as through
    round 12), Haas minus a group equals that group's per-stop gap.
    One row per group: `haas`, `close_rivals`, `midfield`, `top_four`.
    Columns: `group`, `races` and `stop_seconds` (unrounded).
    """
    by_race = pit_stop_gap_by_race(engine, through_round)
    haas = by_race.drop_duplicates("race_id")["haas_median_seconds"]
    groups = by_race.groupby("group")["group_median_seconds"].agg(["size", "mean"])
    rows = [("haas", len(haas), haas.mean())] + [
        (g, int(groups.loc[g, "size"]), groups.loc[g, "mean"]) for g in ("close_rivals", "midfield", "top_four")]
    return pd.DataFrame(rows, columns=["group", "races", "stop_seconds"])


def pit_time_gap_by_race(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Haas's pit-lane time gap per classified car in each 2026 race so far.

    One row per race and comparison group (`close_rivals`, `midfield`,
    `top_four`), only for races with a classified car in both Haas and the
    group. Columns: `race_id`, `round`, `group`, `haas_seconds_per_car` (total
    `pit_stop.time_millis` of Haas's classified cars divided by their number,
    in seconds; a classified car with no stops counts as 0), `group_seconds_per_car`
    (the same for the group) and `gap_seconds` (Haas minus the group; positive
    means Haas loses more time). Ordered by round, then close rivals, midfield,
    top four.
    """
    return read_sql(engine, f"""
        WITH {GROUP_MEMBERS_CTES},
        car_time AS (
            SELECT rr."race_id", rr."driver_id", rr."constructor_id",
                   COALESCE((SELECT SUM(ps."time_millis"::float8) FROM "pit_stop" ps
                             WHERE ps."race_id" = rr."race_id"
                               AND ps."driver_id" = rr."driver_id"), 0) AS ms
            FROM "race_result" rr
            WHERE rr."race_id" IN (SELECT "id" FROM season_races)
              AND rr."position_number" IS NOT NULL
        ),
        per_car AS (
            SELECT c."race_id", m."group", AVG(c.ms) / 1000 AS seconds_per_car
            FROM car_time c JOIN members m ON m."constructor_id" = c."constructor_id"
            GROUP BY c."race_id", m."group"
        )
        SELECT r."id" AS race_id, r."round", g."group",
               h.seconds_per_car AS haas_seconds_per_car,
               g.seconds_per_car AS group_seconds_per_car,
               h.seconds_per_car - g.seconds_per_car AS gap_seconds
        FROM per_car h
        JOIN per_car g ON g."race_id" = h."race_id" AND g."group" <> 'haas'
        JOIN "race" r ON r."id" = h."race_id"
        WHERE h."group" = 'haas'
        ORDER BY r."round", {_group_order('g."group"')}
    """, {"through_round": through_round})


def pit_time_gap_season(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """The season mean of `pit_time_gap_by_race`, one row per comparison group.

    Columns: `group` (`close_rivals`, `midfield`, `top_four`), `races` (races
    in the mean) and `gap_seconds` (mean of the per-race gaps, unrounded).
    """
    return _season_mean(pit_time_gap_by_race(engine, through_round))


def stops_per_classified_car(engine: sqlalchemy.Engine, through_round: int | None = None) -> pd.DataFrame:
    """Pit stops per classified start, 2026 so far, one row per group.

    Groups `haas`, `close_rivals`, `midfield`, `top_four`, in that order.
    Columns: `group`, `stops` (stops made by classified cars), `classified_starts`
    (race results with a `position_number`) and `stops_per_car` (`stops` divided
    by `classified_starts`, unrounded).
    """
    return read_sql(engine, f"""
        WITH {GROUP_MEMBERS_CTES},
        cars AS (
            SELECT m."group", rr."race_id", rr."driver_id"
            FROM members m
            JOIN "race_result" rr ON rr."constructor_id" = m."constructor_id"
            WHERE rr."race_id" IN (SELECT "id" FROM season_races)
              AND rr."position_number" IS NOT NULL
        ),
        stops AS (
            SELECT "race_id", "driver_id", COUNT(*) AS n
            FROM "pit_stop"
            WHERE "race_id" IN (SELECT "id" FROM season_races)
            GROUP BY "race_id", "driver_id"
        )
        SELECT c."group",
               COALESCE(SUM(s.n), 0)::int AS stops,
               COUNT(*) AS classified_starts,
               COALESCE(SUM(s.n), 0)::float8 / COUNT(*) AS stops_per_car
        FROM cars c
        LEFT JOIN stops s ON s."race_id" = c."race_id" AND s."driver_id" = c."driver_id"
        GROUP BY c."group" ORDER BY {_group_order('c."group"')}
    """, {"through_round": through_round})


def climbs(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """Climbs from 7th or lower to 5th or higher, 2006 to 2025 (screen 4).

    One row per climb, as spec.md defines it: from the last season at 7th or
    lower to the first season at 5th or higher, at most two seasons later.
    A renamed team is one team, linked through `constructor_chronology`, and
    standings rows without a `position_number` are ignored.

    Columns: `team_id` (the constructor the team is today), `climb` (the name
    it raced under, or "X to Y" if it changed between the two seasons),
    `from_year`, `to_year`, `from_constructor_id`, `to_constructor_id`,
    `from_position`, `to_position`.
    """
    return read_sql(engine, """
        WITH today AS (  -- the name each rename chain ends on
            SELECT DISTINCT ON ("constructor_id")
                   "constructor_id", "other_constructor_id" AS team_id
            FROM "constructor_chronology"
            ORDER BY "constructor_id", "year_from" DESC
        ),
        links AS (  -- the same chain is listed once per name, hence DISTINCT
            SELECT DISTINCT l."other_constructor_id", l."year_from", l."year_to", t.team_id
            FROM "constructor_chronology" l
            JOIN today t ON t."constructor_id" = l."constructor_id"
        ),
        seasons AS (
            SELECT COALESCE(l.team_id, s."constructor_id") AS team_id,
                   s."year", s."constructor_id", s."position_number"
            FROM "season_constructor_standing" s
            LEFT JOIN links l
              ON l."other_constructor_id" = s."constructor_id"
             AND s."year" >= l."year_from"
             AND (l."year_to" IS NULL OR s."year" <= l."year_to")
            WHERE s."year" BETWEEN 2006 AND 2025
              AND s."position_number" IS NOT NULL
        ),
        pairs AS (  -- each season at 7th or lower with its first top-five season
            SELECT DISTINCT ON (a.team_id, a."year")
                   a.team_id, a."year" AS from_year, b."year" AS to_year,
                   a."constructor_id" AS from_constructor_id,
                   b."constructor_id" AS to_constructor_id,
                   a."position_number" AS from_position,
                   b."position_number" AS to_position
            FROM seasons a
            JOIN seasons b
              ON b.team_id = a.team_id
             AND b."year" BETWEEN a."year" + 1 AND a."year" + 2
             AND b."position_number" <= 5
            WHERE a."position_number" >= 7
            ORDER BY a.team_id, a."year", b."year"
        )
        SELECT p.team_id,
               CASE WHEN f."name" = t."name" THEN f."name"
                    ELSE f."name" || ' to ' || t."name" END AS climb,
               p.from_year, p.to_year, p.from_constructor_id, p.to_constructor_id,
               p.from_position, p.to_position
        FROM pairs p
        JOIN "constructor" f ON f."id" = p.from_constructor_id
        JOIN "constructor" t ON t."id" = p.to_constructor_id
        -- Count a climb once, from the last season at 7th or lower.
        WHERE NOT EXISTS (
            SELECT 1 FROM seasons m
            WHERE m.team_id = p.team_id
              AND m."year" > p.from_year AND m."year" < p.to_year
              AND m."position_number" >= 7)
        ORDER BY p.from_year, climb
    """)


# The four causes of a climb. `avg_finish` is the result, so it is ranked and
# shown but never marked.
_CAUSES = ["q1_gap", "finishing_rate", "mechanical_rate", "pit_stops"]
_MEASURES = ["q1_gap", "avg_finish", "finishing_rate", "mechanical_rate", "pit_stops"]
_CLIMB_KEYS = ["team_id", "climb", "from_year", "to_year"]


def _season_ranks(engine: sqlalchemy.Engine, years: list[int]) -> pd.DataFrame:
    """Every team's rank on each season measure: `year`, `constructor_id`, `measure`, `rank`."""
    return read_sql(engine, f"""
        WITH races AS (SELECT "id", "year" FROM "race" WHERE "year" = ANY(:years)),
        q1 AS (  -- percent behind the fastest Q1 lap of the same race
            SELECT ra."year", q."constructor_id", q."q1_millis"::float8 AS ms,
                   MIN(q."q1_millis") OVER (PARTITION BY q."race_id")::float8 AS best_ms
            FROM "qualifying_result" q JOIN races ra ON ra."id" = q."race_id"
            WHERE q."q1_millis" IS NOT NULL
        ),
        results AS (
            SELECT ra."year", rr."constructor_id", rr."position_number",
                   rr."position_text" NOT IN {_NOT_A_START} AS started,
                   rr."position_number" IS NULL AND rr."reason_retired" IS NOT NULL
                       AND rr."reason_retired" NOT IN {_INCIDENT_REASONS} AS mechanical
            FROM "race_result" rr JOIN races ra ON ra."id" = rr."race_id"
            WHERE rr."position_text" NOT IN {_NOT_AN_ENTRY}
        ),
        stops AS (
            SELECT ra."year", ps."race_id", ps."constructor_id", ps."time_millis"::float8 AS ms
            FROM "pit_stop" ps JOIN races ra ON ra."id" = ps."race_id"
            WHERE ps."time_millis" IS NOT NULL
        ),
        field_stop AS (
            SELECT "race_id", percentile_cont(0.5) WITHIN GROUP (ORDER BY ms) AS median_ms
            FROM stops GROUP BY "race_id"
        ),
        team_stop AS (
            SELECT "year", "race_id", "constructor_id",
                   percentile_cont(0.5) WITHIN GROUP (ORDER BY ms) AS median_ms
            FROM stops GROUP BY "year", "race_id", "constructor_id"
        ),
        measures AS (
            SELECT "year", "constructor_id", 'q1_gap' AS measure,
                   AVG((ms - best_ms) / best_ms * 100) AS value
            FROM q1 GROUP BY "year", "constructor_id"
            UNION ALL
            SELECT "year", "constructor_id", 'avg_finish',
                   AVG("position_number") FILTER (WHERE started)::float8
            FROM results GROUP BY "year", "constructor_id"
            UNION ALL
            SELECT "year", "constructor_id", 'finishing_rate',
                   COUNT("position_number") FILTER (WHERE started)::float8
                       / NULLIF(COUNT(*) FILTER (WHERE started), 0)
            FROM results GROUP BY "year", "constructor_id"
            UNION ALL
            SELECT "year", "constructor_id", 'mechanical_rate',
                   AVG(mechanical::int)::float8
            FROM results GROUP BY "year", "constructor_id"
            UNION ALL
            SELECT t."year", t."constructor_id", 'pit_stops',
                   AVG(t.median_ms - f.median_ms)
            FROM team_stop t JOIN field_stop f ON f."race_id" = t."race_id"
            GROUP BY t."year", t."constructor_id"
        )
        SELECT "year", "constructor_id", measure,
               RANK() OVER (
                   PARTITION BY "year", measure
                   -- Only a higher finishing rate is better; the rest are better low.
                   -- Rounding lets equal values tie despite float noise.
                   ORDER BY ROUND((CASE WHEN measure = 'finishing_rate'
                                        THEN -value ELSE value END)::numeric, 9)
               )::int AS "rank"
        FROM measures
        WHERE value IS NOT NULL
    """, {"years": years})


def climb_ranks(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """Season rank on the five measures for every climb season (screen 4).

    One row per climb, season in its window (a two-season climb includes the
    middle year) and measure, as spec.md defines the season measures. Rank is
    among all teams that season, 1 = best; tied teams share the better rank.

    Columns: `team_id`, `climb`, `from_year`, `to_year`, `year`,
    `constructor_id`, `measure` (`q1_gap`, `avg_finish`, `finishing_rate`,
    `mechanical_rate` or `pit_stops`), `rank`.
    """
    windows = climbs(engine)
    windows["year"] = [list(range(a, b + 1))
                       for a, b in zip(windows["from_year"], windows["to_year"])]
    seasons = windows.explode("year").astype({"year": int})
    # A renamed team raced under the new name only in the last season of its window.
    seasons["constructor_id"] = seasons["from_constructor_id"].where(
        seasons["year"] < seasons["to_year"], seasons["to_constructor_id"])
    ranks = _season_ranks(engine, sorted(set(seasons["year"].tolist())))
    out = seasons.merge(ranks, on=["year", "constructor_id"])
    return out[_CLIMB_KEYS + ["year", "constructor_id", "measure", "rank"]].reset_index(drop=True)


def _rank_change(ranks: pd.DataFrame, end_year: pd.Series, end_name: str,
                 mark_name: str) -> pd.DataFrame:
    """Rank in `from_year` against rank in `end_year`, marking the best cause(s).

    `change` is positive for an improvement. Every cause tied for the largest
    improvement is marked; nothing is marked if no cause improved.
    """
    keys = _CLIMB_KEYS + ["measure"]
    start = ranks[ranks["year"] == ranks["from_year"]]
    end = ranks[ranks["year"] == end_year]
    out = start[keys + ["rank"]].rename(columns={"rank": "from_rank"}).merge(
        end[keys + ["rank"]].rename(columns={"rank": end_name}), on=keys)
    out["change"] = out["from_rank"] - out[end_name]
    is_cause = out["measure"].isin(_CAUSES)
    best = (out["change"].where(is_cause)
            .groupby([out[k] for k in _CLIMB_KEYS]).transform("max"))
    out[mark_name] = is_cause & (out["change"] == best) & (best > 0)
    # Climbs in date order, measures in the order screen 4 lists them.
    order = out["measure"].map(_MEASURES.index)
    return (out.assign(_order=order).sort_values(["from_year", "climb", "_order"])
            .drop(columns="_order").reset_index(drop=True))


def climb_changes(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """Change in rank for each climb and measure (screen 4).

    One row per climb and measure. `change` is `from_rank` minus `to_rank`, so
    positive is an improvement. `changed_most` marks the largest improvement
    among the four causes, every tied one; `avg_finish` is never marked.

    Columns: `team_id`, `climb`, `from_year`, `to_year`, `measure`,
    `from_rank`, `to_rank`, `change`, `changed_most`.
    """
    ranks = climb_ranks(engine)
    return _rank_change(ranks, ranks["to_year"], "to_rank", "changed_most")


def climb_improved_first(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """What improved first in the two-season climbs (screen 4).

    One row per two-season climb and measure, from the last season at 7th or
    lower to the middle year. `improved_first` marks the largest improvement
    among the four causes; none is marked if none improved.

    Columns: `team_id`, `climb`, `from_year`, `to_year`, `middle_year`,
    `measure`, `from_rank`, `middle_rank`, `change`, `improved_first`.
    """
    ranks = climb_ranks(engine)
    two_season = ranks[ranks["to_year"] - ranks["from_year"] == 2]
    middle_year = two_season["from_year"] + 1
    out = _rank_change(two_season, middle_year, "middle_rank", "improved_first")
    out.insert(len(_CLIMB_KEYS), "middle_year", out["from_year"] + 1)
    return out


def database_overview(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """What the gridline database holds, for the cover page (#31).

    One row. Columns: `first_year`, `last_year`, `seasons` (years with race
    results), `grands_prix` (race weekends with results; the unrun 2026 rounds
    are left out, known issue 2), `race_results` (one per driver per race) and
    `pit_stops` (recorded from 1994, known issue 5).
    """
    return read_sql(engine, """
        SELECT min(r."year") AS first_year, max(r."year") AS last_year,
               count(DISTINCT r."year") AS seasons,
               count(DISTINCT rr."race_id") AS grands_prix,
               count(*) AS race_results,
               (SELECT count(*) FROM "pit_stop") AS pit_stops
        FROM "race_result" rr
        JOIN "race" r ON r."id" = rr."race_id"
    """)
