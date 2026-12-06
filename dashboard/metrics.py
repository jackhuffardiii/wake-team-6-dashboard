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



def comparison_groups(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """Who is in each comparison group after the latest 2026 round with results.

    One row per constructor with a 2026 start. Columns: `constructor_id`,
    `position_number` (championship position after that round) and `group`,
    one of `top_four`, `haas`, `close_rivals` or `other_midfield`. The
    midfield is `close_rivals` plus `other_midfield`; Haas is never in a group
    but its own. Positions come from `race_constructor_standing`.
    """
    raise NotImplementedError("Issue #16")


def standings_tie_out(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """Each team's points three ways, after the latest 2026 round with results.

    One row per constructor with a 2026 start. Columns: `constructor_id`,
    `grand_prix_points` (sum of `race_result.points`), `sprint_points` (sum of
    `sprint_race_result.points`) and `standings_points` (the official total
    from `race_constructor_standing`). The first two add up to the third.
    """
    raise NotImplementedError("Issue #16")


def front_to_close_rivals_gap(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """How far the front is from the close rivals, season by season.

    One row per season from 2006 to 2026. Columns: `year`, `gap` (average
    standings points of positions 1 to 4 divided by the average of positions 5
    to 8, a ratio) and `rank` (1 = widest gap). 2006 to 2025 read
    `season_constructor_standing`; 2026 reads `race_constructor_standing`
    after the latest round with results.
    """
    raise NotImplementedError("Issue #16")
