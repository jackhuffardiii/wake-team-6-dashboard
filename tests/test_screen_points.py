"""Issue #23, moved in #46: screen 1, "Where the points go", and the figures that left it.

Each test loads the real app (`streamlit_app.py`) in Streamlit's test harness,
exactly as a viewer opens it, and reads what is on screen. Acceptance tests
check the figures and notes spec.md gives (AC-1 to AC-6, AC-22, AC-24, AC-25).
Reconciliation tests check a figure on screen against an independent answer:
raw result rows pulled with their own SQL and summed in pandas, with groups
read straight from the standings table rather than from `comparison_groups`.

The answer-first restructure (#46) moved figures off screen 1 with their
values unchanged; the moves were approved by Jack Huffard on 7 December 2026.
What the tests expect (design.md):
  * screen 1: split bars (four parts against the close rivals, five against
    the midfield; their values are tested as AC-28); a standings table with a
    "Team" and a "Standings total" column; three tiles: points per start,
    starting position cost, standings;
  * screen 2: Q1 gap ranked bars of four groups, a Q1 gap tile, and average
    qualifying position as a starting grid (one trace per group, its average
    in `customdata`);
  * screen 3, one click down: a table with a "Group" column and the columns
    "Average finishing position", "Places gained" and "Fastest race lap gap"
    (written like "2.51 s (23 laps)");
  * screen 4, one click down: a table with a "Group" column and a "Finishing
    rate" column (written like "83.3% (20 of 24)").
"""

import ast
import base64
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.io as pio
import pytest

from conftest import open_screen, scalar
from dashboard import metrics
from dashboard.metrics import read_sql
from views.screen_points import GROUP_NAMES

ROOT = Path(__file__).resolve().parent.parent
GROUPS = ["Haas", "Close rivals", "Midfield", "Top four"]
# The split bars (AC-28): four parts against the close rivals, five against
# the midfield.
_FOUR = frozenset({"Starting position", "Race pace and everything else", "Breakdowns", "Crashes"})
PARTS = (_FOUR, _FOUR | {"No reason given"})
LATEST_RACE_ID = """(
    SELECT r."id" FROM "race" r
    WHERE r."year" = 2026
      AND EXISTS (SELECT 1 FROM "race_result" x WHERE x."race_id" = r."id")
    ORDER BY r."round" DESC LIMIT 1)"""


# ---------------------------------------------------------------------------
# Loading the screen and reading what is on it
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def screen(engine):
    """Screen 1 as a viewer first sees it (default view, through round 12)."""
    return open_screen("points")


# Figures that moved off screen 1 in the answer-first restructure (#46),
# values unchanged; moves approved by Jack Huffard, 7 December 2026.
@pytest.fixture(scope="module")
def speed(engine):
    """Screen 2, One-lap speed: Q1 gap, and average qualifying position as a starting grid."""
    return open_screen("speed")


@pytest.fixture(scope="module")
def race_pace(engine):
    """Screen 3, Race pace: average finishing position, places gained and race lap gap, one click down."""
    return open_screen("race-pace")


@pytest.fixture(scope="module")
def reliability(engine):
    """Screen 4, Reliability: finishing rate, one click down."""
    return open_screen("reliability")


def _blocks(app) -> list[str]:
    """Every piece of text on screen: headlines, captions, notes, markdown."""
    elements = [*app.title, *app.header, *app.subheader, *app.caption,
                *app.markdown, *app.text, *app.info, *app.success, *app.warning]
    return [str(e.value).replace("−", "-") for e in elements]


def _block_with(app, *needles: str) -> str | None:
    """The first text block holding every needle (case ignored), or None."""
    for block in _blocks(app):
        if all(n.lower() in block.lower() for n in needles):
            return block
    return None


def _figures(app):
    return [pio.from_json(json.dumps(json.loads(e.proto.spec))) for e in app.get("plotly_chart")]


def _bars(fig) -> dict:
    """Label to value; a trailing "(23 laps)" on a label is not part of the name.
    A chart with no traces (the starting grid, all images) has no bars."""
    if not fig.data or fig.data[0].y is None:
        return {}
    labels = [re.sub(r"\s*\(.*\)\s*$", "", str(y)) for y in fig.data[0].y]
    return dict(zip(labels, [float(x) for x in _unpack(fig.data[0].x)]))


def _unpack(values):
    """Bar values as a list; Plotly 7 may hand them over packed as {dtype, bdata}."""
    if isinstance(values, dict) and "bdata" in values:
        return np.frombuffer(base64.b64decode(values["bdata"]), dtype=values["dtype"])
    return values


def _group_bar(app, expected: dict):
    """The ranked bar chart of four groups whose values match `expected`."""
    seen = []
    for fig in _figures(app):
        bars = _bars(fig)
        seen.append(bars)
        if set(bars) == set(expected) and all(
                f"{bars[g]:.2f}" == f"{expected[g]:.2f}" for g in expected):
            return bars
    pytest.fail(f"no bar chart on screen shows {expected}; charts found: {seen}")


def _split_bar(app, starting_position: float) -> dict:
    """The split bar whose Starting position part is `starting_position`."""
    seen = []
    for fig in _figures(app):
        bars = _bars(fig)
        seen.append(bars)
        if set(bars) in PARTS and f"{bars['Starting position']:.2f}" == f"{starting_position:.2f}":
            return bars
    pytest.fail(f"no split bar on screen starts with {starting_position}; charts found: {seen}")


def _table(app, column: str) -> pd.DataFrame:
    """The table on screen that has `column`."""
    for el in app.dataframe:
        df = el.value
        if column in df.columns:
            return df
    pytest.fail(f"no table on screen has a column called {column!r}")


def _group_table(app, column: str) -> pd.DataFrame:
    df = _table(app, column)
    return df.set_index("Group") if "Group" in df.columns else df


def _lap_gap(app) -> dict:
    """The race lap gap column of screen 3's table: {group: seconds}."""
    table = _group_table(app, "Fastest race lap gap")
    return {g: _number(table.loc[g, "Fastest race lap gap"]) for g in GROUPS}


def _number(cell) -> float:
    return float(re.search(r"-?\d+(?:\.\d+)?", str(cell).replace("−", "-")).group())


def _tile(app, label: str):
    for m in app.metric:
        if label.lower() in m.label.lower():
            return m
    pytest.fail(f"no number tile on screen is labelled like {label!r}; tiles: {[m.label for m in app.metric]}")


# ---------------------------------------------------------------------------
# Independent answers (raw rows, summed in pandas)
# ---------------------------------------------------------------------------

def _starts(engine) -> pd.DataFrame:
    """Every 2026 start, one row each (not DNQ, DNPQ, DNS, DNP or EX)."""
    rows = read_sql(engine, """
        SELECT rr."constructor_id", rr."grid_position_number" AS grid,
               COALESCE(rr."points", 0)::float8 AS pts,
               (rr."position_number" IS NOT NULL) AS classified
        FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
        WHERE r."year" = 2026
          AND rr."position_text" NOT IN ('DNQ','DNPQ','DNS','DNP','EX')""")
    rows["classified"] = rows["classified"].astype(bool)
    return rows


def _standing(engine) -> pd.DataFrame:
    return read_sql(engine, f"""
        SELECT s."constructor_id", c."name", s."position_number", s."points"::float8 AS points
        FROM "race_constructor_standing" s JOIN "constructor" c ON c."id" = s."constructor_id"
        WHERE s."race_id" = {LATEST_RACE_ID}
        ORDER BY s."position_number" """)


def _teams(engine) -> dict[str, list[str]]:
    """Groups straight from the standings: positions 1-4, 5-8 and 5+, Haas apart."""
    st = _standing(engine)
    rest = st[st["constructor_id"] != "haas"]
    return {
        "haas": ["haas"],
        "top": list(rest[rest["position_number"] <= 4]["constructor_id"]),
        "close": list(rest[rest["position_number"].between(5, 8)]["constructor_id"]),
        "mid": list(rest[rest["position_number"] > 4]["constructor_id"]),
    }


def _per_start(starts, ids) -> float:
    s = starts[starts["constructor_id"].isin(ids)]
    return s["pts"].sum() / len(s)


def _expected_per_start(starts, ids) -> float:
    """Mean expected points from the grid slots the group's cars started in."""
    curve = starts.dropna(subset=["grid"]).groupby("grid")["pts"].mean()
    s = starts[starts["constructor_id"].isin(ids)].dropna(subset=["grid"])
    return s["grid"].map(curve).mean()


# ---------------------------------------------------------------------------
# AC-1 and AC-2: one-lap speed, now on screen 2
# ---------------------------------------------------------------------------

def test_ac1_average_qualifying_position_by_group(speed, engine):
    """The group chips came off the grid (approved by Jack Huffard, 8 December
    2026): Haas's 15.21 and its 3.40 to the close rivals' 11.81 stay on screen in
    the tile, and every group's figure still reconciles below."""
    tile = _tile(speed, "average qualifying position")
    assert tile.value == "15.21" and "3.40" in tile.delta
    shown = metrics.average_qualifying_position(engine).set_index("group")["average_position"]
    assert {GROUP_NAMES[g]: f"{v:.2f}" for g, v in shown.items()} == {
        "Haas": "15.21", "Close rivals": "11.81", "Midfield": "15.21", "Top four": "4.53"}


def test_ac1_haas_qualifying_position_reconciles_to_qualifying_rows(speed, engine):
    independent = scalar(engine, """
        SELECT AVG(q."position_number")::float8 FROM "qualifying_result" q
        JOIN "race" r ON r."id" = q."race_id"
        WHERE r."year" = 2026 AND q."constructor_id" = 'haas'""")
    assert _tile(speed, "average qualifying position").value == f"{float(independent):.2f}"


def test_ac2_q1_gap_to_fastest_by_group(speed):
    _group_bar(speed, {"Haas": 1.25, "Close rivals": 0.95, "Midfield": 1.54, "Top four": 0.39})


def test_ac2_haas_q1_gap_tile_reconciles_to_q1_times(speed, engine):
    q1 = read_sql(engine, """
        SELECT q."race_id", q."constructor_id", q."q1_millis"::float8 AS ms
        FROM "qualifying_result" q JOIN "race" r ON r."id" = q."race_id"
        WHERE r."year" = 2026 AND q."q1_millis" IS NOT NULL""")
    q1["gap"] = (q1["ms"] - q1.groupby("race_id")["ms"].transform("min")) / 1000
    independent = q1[q1["constructor_id"] == "haas"]["gap"].mean()
    tile = _tile(speed, "q1 gap")
    assert _number(tile.value) == round(independent, 2)
    assert tile.value.endswith("s")  # written in seconds, like "1.25 s"


# ---------------------------------------------------------------------------
# AC-3 and AC-22: race pace detail, now one click down on screen 3
# ---------------------------------------------------------------------------

def test_ac3_average_finishing_position_and_places_gained(race_pace):
    table = _group_table(race_pace, "Average finishing position")
    finishing = {g: f"{_number(table.loc[g, 'Average finishing position']):.2f}" for g in GROUPS}
    gained = {g: f"{_number(table.loc[g, 'Places gained']):.2f}" for g in GROUPS}
    assert finishing == {"Haas": "12.75", "Close rivals": "10.22", "Midfield": "12.19", "Top four": "4.78"}
    assert gained == {"Haas": "1.65", "Close rivals": "1.58", "Midfield": "2.20", "Top four": "0.16"}


def test_ac22_fastest_race_lap_gap_by_group(race_pace):
    shown = {g: f"{v:.2f}" for g, v in _lap_gap(race_pace).items()}
    assert shown == {"Haas": "2.51", "Close rivals": "1.90", "Midfield": "2.69", "Top four": "0.72"}


def test_ac22_lap_counts_are_shown_next_to_the_race_lap_gap(race_pace):
    """AC-22 gives each figure with its laps: 23 (Haas), 69, 139 and 90 laps."""
    table = _group_table(race_pace, "Fastest race lap gap")
    for group, laps in {"Haas": 23, "Close rivals": 69, "Midfield": 139, "Top four": 90}.items():
        cell = str(table.loc[group, "Fastest race lap gap"])
        assert f"{laps} laps" in cell, f"{group}: {cell!r} should show {laps} laps"


def test_ac22_note_says_one_lap_per_driver_per_race(race_pace):
    assert _block_with(race_pace, "one lap per driver per race"), (
        "the screen must say the race lap gap uses one lap per driver per race")


def test_ac22_haas_race_lap_gap_reconciles_to_fastest_laps(race_pace, engine):
    laps = read_sql(engine, """
        SELECT f."race_id", f."constructor_id", f."time_millis"::float8 AS ms
        FROM "fastest_lap" f JOIN "race" r ON r."id" = f."race_id"
        WHERE r."year" = 2026 AND f."time_millis" IS NOT NULL""")
    laps["gap"] = (laps["ms"] - laps.groupby("race_id")["ms"].transform("min")) / 1000
    independent = laps[laps["constructor_id"] == "haas"]["gap"].mean()
    assert round(_lap_gap(race_pace)["Haas"], 2) == round(independent, 2)


# ---------------------------------------------------------------------------
# AC-4: finishing rate, now one click down on screen 4
# ---------------------------------------------------------------------------

def test_ac4_finishing_rate_with_start_counts(reliability):
    table = _group_table(reliability, "Finishing rate")
    expected = {"Haas": ("83.3%", "20 of 24"), "Close rivals": ("92.8%", "64 of 69"),
                "Midfield": ("77.9%", "109 of 140"), "Top four": ("88.2%", "82 of 93")}
    for group, (rate, counts) in expected.items():
        cell = str(table.loc[group, "Finishing rate"])
        assert rate in cell and counts in cell, f"{group}: {cell!r} should show {rate} ({counts})"


def test_ac4_haas_finishing_rate_reconciles_to_result_rows(reliability, engine):
    starts = _starts(engine)
    haas = starts[starts["constructor_id"] == "haas"]
    cell = str(_group_table(reliability, "Finishing rate").loc["Haas", "Finishing rate"])
    assert f"{100 * haas['classified'].sum() / len(haas):.1f}%" in cell
    assert f"{haas['classified'].sum()} of {len(haas)}" in cell


# ---------------------------------------------------------------------------
# Every group's values tied to raw rows (Haas alone is not enough)
# ---------------------------------------------------------------------------

def _group_ids(engine) -> dict[str, list[str]]:
    teams = _teams(engine)
    return {"Haas": teams["haas"], "Close rivals": teams["close"],
            "Midfield": teams["mid"], "Top four": teams["top"]}


def _mean_gap_to_fastest(engine, sql: str, ids: list[str]) -> float:
    """Mean gap to each race's fastest time over a group's rows, in seconds."""
    rows = read_sql(engine, sql)
    rows["gap"] = (rows["ms"] - rows.groupby("race_id")["ms"].transform("min")) / 1000
    return rows[rows["constructor_id"].isin(ids)]["gap"].mean()


def test_all_groups_average_qualifying_position_reconciles_to_qualifying_rows(speed, engine):
    rows = read_sql(engine, """
        SELECT q."constructor_id", q."position_number"::float8 AS pos
        FROM "qualifying_result" q JOIN "race" r ON r."id" = q."race_id"
        WHERE r."year" = 2026 AND q."position_number" IS NOT NULL""")
    grid = {GROUP_NAMES[g]: v for g, v in
            metrics.average_qualifying_position(engine).set_index("group")["average_position"].items()}
    for group, ids in _group_ids(engine).items():
        independent = rows[rows["constructor_id"].isin(ids)]["pos"].mean()
        assert round(grid[group], 2) == round(independent, 2), group


def test_all_groups_q1_gap_reconciles_to_q1_times(speed, engine):
    sql = """SELECT q."race_id", q."constructor_id", q."q1_millis"::float8 AS ms
             FROM "qualifying_result" q JOIN "race" r ON r."id" = q."race_id"
             WHERE r."year" = 2026 AND q."q1_millis" IS NOT NULL"""
    shown = _group_bar(speed, {"Haas": 1.25, "Close rivals": 0.95, "Midfield": 1.54, "Top four": 0.39})
    for group, ids in _group_ids(engine).items():
        assert round(shown[group], 2) == round(_mean_gap_to_fastest(engine, sql, ids), 2), group


def test_all_groups_race_lap_gap_reconciles_to_fastest_laps(race_pace, engine):
    sql = """SELECT f."race_id", f."constructor_id", f."time_millis"::float8 AS ms
             FROM "fastest_lap" f JOIN "race" r ON r."id" = f."race_id"
             WHERE r."year" = 2026 AND f."time_millis" IS NOT NULL"""
    shown = _lap_gap(race_pace)
    for group, ids in _group_ids(engine).items():
        assert round(shown[group], 2) == round(_mean_gap_to_fastest(engine, sql, ids), 2), group


def test_all_groups_finishing_rate_reconciles_to_result_rows(reliability, engine):
    starts = _starts(engine)
    table = _group_table(reliability, "Finishing rate")
    for group, ids in _group_ids(engine).items():
        rows = starts[starts["constructor_id"].isin(ids)]
        cell = str(table.loc[group, "Finishing rate"])
        assert f"{100 * rows['classified'].sum() / len(rows):.1f}%" in cell, group
        assert f"{rows['classified'].sum()} of {len(rows)}" in cell, group


# ---------------------------------------------------------------------------
# AC-5: the points-per-start gap and its parts (split values: AC-28 in
# test_restructure_screens.py); the three tiles
# ---------------------------------------------------------------------------

def test_ac5_gap_to_close_rivals_is_stated(screen):
    assert _block_with(screen, "close rivals", "1.18"), "the gap to the close rivals (1.18) is not stated"


def test_ac5_gap_to_midfield_is_stated(screen):
    assert _block_with(screen, "midfield", "0.26"), "the gap to the midfield (0.26) is not stated"


def test_ac5_parts_add_up_to_the_gap_reconciled_to_result_rows(screen, engine):
    starts, teams = _starts(engine), _teams(engine)
    haas = _per_start(starts, teams["haas"])
    for starting, ids in [(1.41, teams["close"]), (0.51, teams["mid"])]:
        bars = _split_bar(screen, starting)
        gap = _per_start(starts, ids) - haas
        assert abs(sum(bars.values()) - gap) <= 0.01
        start_cost = _expected_per_start(starts, ids) - _expected_per_start(starts, teams["haas"])
        assert round(bars["Starting position"], 2) == round(start_cost, 2)


def test_ac5_top_four_reference_figures(screen, engine):
    assert _block_with(screen, "top four", "10.11", "10.34"), (
        "the top-four starting position cost (10.11) and gap (10.34) should sit together as text")
    starts, teams = _starts(engine), _teams(engine)
    gap = _per_start(starts, teams["top"]) - _per_start(starts, teams["haas"])
    cost = _expected_per_start(starts, teams["top"]) - _expected_per_start(starts, teams["haas"])
    assert (round(gap, 2), round(cost, 2)) == (10.34, 10.11)


def test_ac5_headline_states_the_takeaway_with_its_numbers(screen):
    sentences = [str(s.value) for s in screen.subheader]
    assert any("1.41" in s and "1.18" in s for s in sentences), (
        f"a headline should state that starting position costs 1.41 of the 1.18 gap; found {sentences}")


def test_ac5_three_tiles_with_a_comparison_each(screen):
    """design.md: up to three tiles; the Q1 gap tile moved to screen 2."""
    tiles = {t: _tile(screen, t) for t in ["points per start", "starting position", "standings"]}
    assert len(screen.metric) == 3
    assert tiles["points per start"].value == "0.83" and "1.18" in tiles["points per start"].delta
    assert tiles["starting position"].value == "1.41" and tiles["starting position"].delta
    assert tiles["standings"].value == "21" and "42" in tiles["standings"].delta
    assert "6th" in tiles["standings"].delta


def test_ac5_haas_points_per_start_tile_reconciles_to_result_rows(screen, engine):
    independent = scalar(engine, """
        SELECT SUM(COALESCE(rr."points", 0))::float8 / COUNT(*)
        FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
        WHERE r."year" = 2026 AND rr."constructor_id" = 'haas'
          AND rr."position_text" NOT IN ('DNQ','DNPQ','DNS','DNP','EX')""")
    assert _tile(screen, "points per start").value == f"{float(independent):.2f}"


def test_ac5_standings_tile_reconciles_to_the_standings_table(screen, engine):
    st = _standing(engine).set_index("constructor_id")
    sixth = st[st["position_number"] == 6]["points"].iloc[0]
    tile = _tile(screen, "standings")
    assert tile.value == f"{int(st.loc['haas', 'points'])}"
    assert _number(tile.delta) == abs(st.loc["haas", "points"] - sixth)


def test_design_every_tile_has_a_comparison(screen):
    """design.md: each tile is shown against a comparison. Red no longer marks
    a loss (F1 theme), so the delta's color is not checked."""
    assert screen.metric, "no number tiles on screen"
    for tile in screen.metric:
        assert tile.delta, f"tile {tile.label!r} has no comparison"


# ---------------------------------------------------------------------------
# AC-6: standings totals for the tie-out
# ---------------------------------------------------------------------------

def test_ac6_standings_totals_for_every_team(screen):
    table = _table(screen, "Standings total")
    totals = {str(team).lower(): int(total) for team, total in zip(table["Team"], table["Standings total"])}
    expected = {"haas": 21, "racing bulls": 66, "alpine": 63, "audi": 16, "williams": 11,
                "aston martin": 3, "cadillac": 0, "mercedes": 425, "ferrari": 338,
                "mclaren": 263, "red bull": 186}
    assert totals == expected


def test_ac6_standings_totals_reconcile_to_the_standings_table(screen, engine):
    table = _table(screen, "Standings total")
    on_screen = dict(zip(table["Team"], table["Standings total"].astype(int)))
    independent = {name: int(points) for name, points in zip(_standing(engine)["name"], _standing(engine)["points"])}
    assert on_screen == independent


# ---------------------------------------------------------------------------
# AC-24 and AC-25: the notes
# ---------------------------------------------------------------------------

def test_ac24_note_gives_the_range_across_the_three_grid_curves(screen):
    note = _block_with(screen, "1.41", "-0.32", "0.98", "1.09", "0.11", "0.00")
    assert note, ("one note should give the starting position cost on the 2026, 2025-26 and 2022-26 curves "
                  "(1.41, 0.98 and 1.09) and race pace and everything else (-0.32, 0.11 and 0.00)")
    assert "2025" in note and "2022" in note


def test_ac25_note_ranks_the_2026_front_to_close_rivals_gap(screen):
    note = _block_with(screen, "7.30", "4th", "21")
    assert note, "the screen should say the 2026 gap is 7.30 times, the 4th widest of 21 seasons"
    for behind in ["2024", "9.03", "2007", "7.63", "2011", "7.43"]:
        assert behind in note, f"the note should name the wider seasons; {behind!r} is missing"


def test_ac25_front_to_close_rivals_gap_reconciles_to_standings(screen, engine):
    independent = scalar(engine, f"""
        SELECT AVG(s."points") FILTER (WHERE s."position_number" <= 4)::float8
             / AVG(s."points") FILTER (WHERE s."position_number" BETWEEN 5 AND 8)
        FROM "race_constructor_standing" s WHERE s."race_id" = {LATEST_RACE_ID}""")
    assert _block_with(screen, f"{float(independent):.2f}", "21"), (
        f"the screen should state the 2026 gap as {float(independent):.2f} times")


# ---------------------------------------------------------------------------
# How the screen is built: charts.py for everything drawn, cached loaders
# ---------------------------------------------------------------------------

CORE = {"metrics.py", "db.py", "charts.py", "__init__.py"}
SCREEN_FIGURES = {"points_gap_split", "finishing_cost_by_cause", "points_per_start", "standings_tie_out",
                  "front_to_close_rivals_gap", "average_qualifying_position",
                  "q1_gap_to_fastest", "average_finishing_position",
                  "average_places_gained", "finishing_rate", "fastest_lap_gap"}


def _app_files() -> list[Path]:
    """The app's own screens: the entry point and any page or view modules."""
    files = [ROOT / "streamlit_app.py"]
    for folder in ["pages", "screens", "views"]:
        files += sorted((ROOT / folder).rglob("*.py")) if (ROOT / folder).is_dir() else []
    files += [p for p in sorted((ROOT / "dashboard").rglob("*.py")) if p.name not in CORE]
    return files


def _metric_names() -> set[str]:
    tree = ast.parse((ROOT / "dashboard" / "metrics.py").read_text(encoding="utf-8"))
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")}


def _calls(tree) -> set[str]:
    """Dotted names called anywhere in `tree`, such as 'charts.split_bar'."""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
                found.add(f"{f.value.id}.{f.attr}")
            elif isinstance(f, ast.Name):
                found.add(f.id)
    return found


def _is_cached_ten_minutes(fn: ast.FunctionDef) -> bool:
    for d in fn.decorator_list:
        if (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == "cache_data"
                and any(k.arg == "ttl" and isinstance(k.value, ast.Constant) and k.value.value == 600
                        for k in d.keywords)):
            return True
    return False


def test_every_loader_is_cached_for_ten_minutes_and_screen_1_uses_its_figures():
    metrics = _metric_names()
    used, uncached = set(), []
    for path in _app_files():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
            names = {c.split(".")[-1] for c in _calls(fn)} & metrics
            if names:
                used |= names
                if not _is_cached_ten_minutes(fn):
                    uncached.append(f"{path.name}:{fn.name}")
    assert not uncached, f"loaders without @st.cache_data(ttl=600): {uncached}"
    assert SCREEN_FIGURES <= used, f"screen 1 does not load: {sorted(SCREEN_FIGURES - used)}"


def test_every_headline_tile_and_chart_goes_through_charts_py():
    called, direct = set(), []
    for path in _app_files():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        called |= _calls(tree)
        direct += [f"{path.name}: {c}" for c in sorted(_calls(tree))
                   if c in {"st.metric", "st.plotly_chart", "st.subheader"} or c.startswith(("px.", "go."))]
    assert not direct, f"drawn outside dashboard/charts.py: {direct}"
    # split_bar left the list in #29 (approved by Simon Malone, 8 December 2026):
    # screens 3 and 5 no longer draw bars from a zero line; screen 1 draws a waterfall.
    for helper in ["headline", "kpi_row", "waterfall", "ranked_bar", "show"]:
        assert f"charts.{helper}" in called, f"screen 1 never calls charts.{helper}"


def test_headline_states_the_budget_call(screen):
    """Screen 1 opens with the recommendation in budget words (step-back, 8 December)."""
    first = str(screen.subheader[0].value)
    assert "qualifying speed" in first.lower() and "1.41" in first, (
        f"the first headline should name qualifying speed as where 2027 money goes; found {first!r}")


def test_split_is_a_waterfall_ending_at_the_gap(screen):
    """The parts sit in the first trace; a second trace is the total gap (1.18)."""
    totals = [float(_unpack(fig.data[1].x)[0]) for fig in _figures(screen)
              if len(fig.data) == 2 and fig.data[1].y[0].startswith("Gap to the close rivals")]
    assert totals and f"{totals[0]:.2f}" == "1.18", f"no waterfall total of 1.18 on screen 1; found {totals}"
