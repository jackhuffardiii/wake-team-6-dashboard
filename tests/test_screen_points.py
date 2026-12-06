"""Issue #23: screen 1, "Where the points go", and the four-screen navigation.

Each test loads the real app (`streamlit_app.py`) in Streamlit's test harness,
exactly as a viewer opens it, and reads what is on screen. Acceptance tests
check the figures and notes spec.md gives (AC-1 to AC-6, AC-22, AC-24, AC-25).
Reconciliation tests check a figure on screen against an independent answer:
raw result rows pulled with their own SQL and summed in pandas, with groups
read straight from the standings table rather than from `comparison_groups`.

What the tests expect the screen to look like (design.md, screen 1):
  * the app opens on screen 1;
  * a table with a "Group" column (Haas, Close rivals, Midfield, Top four) and
    the columns "Average qualifying position", "Average finishing position",
    "Places gained" and "Finishing rate" (written like "83.3% (20 of 24)");
  * two ranked bars of four groups (Q1 gap, fastest race lap gap);
  * two split bars of three parts, "Starting position", "Race pace and
    everything else" and "Finishing", one against the close rivals and one
    against the midfield;
  * a standings table with a "Team" and a "Standings total" column;
  * four tiles: points per start, starting position cost, Q1 gap, standings.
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
from streamlit.proto.Metric_pb2 import Metric as MetricProto
from streamlit.testing.v1 import AppTest

from conftest import scalar
from dashboard.metrics import read_sql

ROOT = Path(__file__).resolve().parent.parent
GROUPS = ["Haas", "Close rivals", "Midfield", "Top four"]
PARTS = {"Starting position", "Race pace and everything else", "Finishing"}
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
    """The app as a viewer first sees it (default view, through round 12)."""
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=180).run()
    assert not app.exception, [e.value for e in app.exception]
    return app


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
    """Label to value; a trailing "(23 laps)" on a label is not part of the name."""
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
        if set(bars) == PARTS and f"{bars['Starting position']:.2f}" == f"{starting_position:.2f}":
            return bars
    pytest.fail(f"no split bar on screen starts with {starting_position}; charts found: {seen}")


def _table(app, column: str) -> pd.DataFrame:
    """The table on screen that has `column`."""
    for el in app.dataframe:
        df = el.value
        if column in df.columns:
            return df
    pytest.fail(f"no table on screen has a column called {column!r}")


def _group_table(app) -> pd.DataFrame:
    df = _table(app, "Average qualifying position")
    return df.set_index("Group") if "Group" in df.columns else df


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
# Navigation
# ---------------------------------------------------------------------------

def test_navigation_reaches_four_screens(engine):
    """Four screens, in the order Elena asked for them, reachable from the menu."""
    def page():
        import runpy
        import streamlit as st

        real = st.navigation

        def record(pages, *args, **kwargs):
            flat = [p for v in pages.values() for p in v] if isinstance(pages, dict) else list(pages)
            st.session_state["_page_titles"] = [p.title for p in flat]
            return real(pages, *args, **kwargs)

        st.navigation = record
        runpy.run_path("streamlit_app.py", run_name="__main__")

    app = AppTest.from_function(page, default_timeout=180).run()
    titles = app.session_state["_page_titles"] if "_page_titles" in app.session_state else []
    assert len(titles) == 4, f"the app should offer four screens through st.navigation, found {titles}"
    for title, wanted in zip(titles, ["points", "reliability", "pit lane", "climbed"]):
        assert wanted in title.lower(), f"screen {title!r} is out of order or misnamed (expected {wanted!r})"


# ---------------------------------------------------------------------------
# AC-1 to AC-4: one-lap speed, race pace and finishing, by group
# ---------------------------------------------------------------------------

def test_ac1_average_qualifying_position_by_group(screen):
    table = _group_table(screen)
    shown = {g: f"{_number(table.loc[g, 'Average qualifying position']):.2f}" for g in GROUPS}
    assert shown == {"Haas": "15.21", "Close rivals": "11.81", "Midfield": "15.21", "Top four": "4.53"}


def test_ac1_haas_qualifying_position_reconciles_to_qualifying_rows(screen, engine):
    independent = scalar(engine, """
        SELECT AVG(q."position_number")::float8 FROM "qualifying_result" q
        JOIN "race" r ON r."id" = q."race_id"
        WHERE r."year" = 2026 AND q."constructor_id" = 'haas'""")
    on_screen = _number(_group_table(screen).loc["Haas", "Average qualifying position"])
    assert round(on_screen, 2) == round(float(independent), 2)


def test_ac2_q1_gap_to_fastest_by_group(screen):
    _group_bar(screen, {"Haas": 1.25, "Close rivals": 0.95, "Midfield": 1.54, "Top four": 0.39})


def test_ac2_haas_q1_gap_tile_reconciles_to_q1_times(screen, engine):
    q1 = read_sql(engine, """
        SELECT q."race_id", q."constructor_id", q."q1_millis"::float8 AS ms
        FROM "qualifying_result" q JOIN "race" r ON r."id" = q."race_id"
        WHERE r."year" = 2026 AND q."q1_millis" IS NOT NULL""")
    q1["gap"] = (q1["ms"] - q1.groupby("race_id")["ms"].transform("min")) / 1000
    independent = q1[q1["constructor_id"] == "haas"]["gap"].mean()
    tile = _tile(screen, "q1 gap")
    assert _number(tile.value) == round(independent, 2)
    assert tile.value.endswith("s")  # written in seconds, like "1.25 s"


def test_ac3_average_finishing_position_and_places_gained(screen):
    table = _group_table(screen)
    finishing = {g: f"{_number(table.loc[g, 'Average finishing position']):.2f}" for g in GROUPS}
    gained = {g: f"{_number(table.loc[g, 'Places gained']):.2f}" for g in GROUPS}
    assert finishing == {"Haas": "12.75", "Close rivals": "10.22", "Midfield": "12.19", "Top four": "4.78"}
    assert gained == {"Haas": "1.65", "Close rivals": "1.58", "Midfield": "2.20", "Top four": "0.16"}


def test_ac4_finishing_rate_with_start_counts(screen):
    table = _group_table(screen)
    expected = {"Haas": ("83.3%", "20 of 24"), "Close rivals": ("92.8%", "64 of 69"),
                "Midfield": ("77.9%", "109 of 140"), "Top four": ("88.2%", "82 of 93")}
    for group, (rate, counts) in expected.items():
        cell = str(table.loc[group, "Finishing rate"])
        assert rate in cell and counts in cell, f"{group}: {cell!r} should show {rate} ({counts})"


def test_ac4_haas_finishing_rate_reconciles_to_result_rows(screen, engine):
    starts = _starts(engine)
    haas = starts[starts["constructor_id"] == "haas"]
    cell = str(_group_table(screen).loc["Haas", "Finishing rate"])
    assert f"{100 * haas['classified'].sum() / len(haas):.1f}%" in cell
    assert f"{haas['classified'].sum()} of {len(haas)}" in cell


# ---------------------------------------------------------------------------
# AC-22: fastest race lap gap, and the one-lap-per-driver note
# ---------------------------------------------------------------------------

def test_ac22_fastest_race_lap_gap_by_group(screen):
    _group_bar(screen, {"Haas": 2.51, "Close rivals": 1.90, "Midfield": 2.69, "Top four": 0.72})


def test_ac22_lap_counts_are_shown_next_to_the_race_lap_gap(screen):
    """AC-22 gives each figure with its laps: 23 (Haas), 69, 139 and 90 laps."""
    wanted = ["23 laps", "69 laps", "139 laps", "90 laps"]
    lap_chart_labels = []
    for fig in _figures(screen):
        bars = _bars(fig)
        if set(bars) and all(f"{bars[g]:.2f}" == f"{v:.2f}" for g, v in
                             {"Haas": 2.51, "Close rivals": 1.90, "Midfield": 2.69, "Top four": 0.72}.items()
                             if g in bars) and set(bars) >= {"Haas", "Top four"}:
            lap_chart_labels += [str(label) for label in fig.data[0].y]
            lap_chart_labels += [str(t) for t in (fig.data[0].text if fig.data[0].text is not None else [])]
    shown = " | ".join(lap_chart_labels + _blocks(screen))
    missing = [w for w in wanted if w not in shown]
    assert not missing, f"the race lap gap should show its lap counts; missing {missing}"


def test_ac22_note_says_one_lap_per_driver_per_race(screen):
    assert _block_with(screen, "one lap per driver per race"), (
        "the screen must say the race lap gap uses one lap per driver per race")


def test_ac22_haas_race_lap_gap_reconciles_to_fastest_laps(screen, engine):
    laps = read_sql(engine, """
        SELECT f."race_id", f."constructor_id", f."time_millis"::float8 AS ms
        FROM "fastest_lap" f JOIN "race" r ON r."id" = f."race_id"
        WHERE r."year" = 2026 AND f."time_millis" IS NOT NULL""")
    laps["gap"] = (laps["ms"] - laps.groupby("race_id")["ms"].transform("min")) / 1000
    independent = laps[laps["constructor_id"] == "haas"]["gap"].mean()
    bars = _group_bar(screen, {"Haas": 2.51, "Close rivals": 1.90, "Midfield": 2.69, "Top four": 0.72})
    assert round(bars["Haas"], 2) == round(independent, 2)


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


def test_all_groups_average_qualifying_position_reconciles_to_qualifying_rows(screen, engine):
    rows = read_sql(engine, """
        SELECT q."constructor_id", q."position_number"::float8 AS pos
        FROM "qualifying_result" q JOIN "race" r ON r."id" = q."race_id"
        WHERE r."year" = 2026 AND q."position_number" IS NOT NULL""")
    table = _group_table(screen)
    for group, ids in _group_ids(engine).items():
        independent = rows[rows["constructor_id"].isin(ids)]["pos"].mean()
        assert round(_number(table.loc[group, "Average qualifying position"]), 2) == round(independent, 2), group


def test_all_groups_q1_gap_reconciles_to_q1_times(screen, engine):
    sql = """SELECT q."race_id", q."constructor_id", q."q1_millis"::float8 AS ms
             FROM "qualifying_result" q JOIN "race" r ON r."id" = q."race_id"
             WHERE r."year" = 2026 AND q."q1_millis" IS NOT NULL"""
    shown = {}
    for fig in _figures(screen):
        if set(_bars(fig)) == set(GROUPS):
            shown = _bars(fig)
            break  # the Q1 chart is drawn before the race lap chart
    for group, ids in _group_ids(engine).items():
        assert round(shown[group], 2) == round(_mean_gap_to_fastest(engine, sql, ids), 2), group


def test_all_groups_race_lap_gap_reconciles_to_fastest_laps(screen, engine):
    sql = """SELECT f."race_id", f."constructor_id", f."time_millis"::float8 AS ms
             FROM "fastest_lap" f JOIN "race" r ON r."id" = f."race_id"
             WHERE r."year" = 2026 AND f."time_millis" IS NOT NULL"""
    shown = _group_bar(screen, {"Haas": 2.51, "Close rivals": 1.90, "Midfield": 2.69, "Top four": 0.72})
    for group, ids in _group_ids(engine).items():
        assert round(shown[group], 2) == round(_mean_gap_to_fastest(engine, sql, ids), 2), group


def test_all_groups_finishing_rate_reconciles_to_result_rows(screen, engine):
    starts = _starts(engine)
    table = _group_table(screen)
    for group, ids in _group_ids(engine).items():
        rows = starts[starts["constructor_id"].isin(ids)]
        cell = str(table.loc[group, "Finishing rate"])
        assert f"{100 * rows['classified'].sum() / len(rows):.1f}%" in cell, group
        assert f"{rows['classified'].sum()} of {len(rows)}" in cell, group


# ---------------------------------------------------------------------------
# AC-5: the points-per-start gap and its three parts; the four tiles
# ---------------------------------------------------------------------------

def test_ac5_gap_to_close_rivals_split_into_three_parts(screen):
    bars = _split_bar(screen, 1.41)
    assert {p: f"{v:.2f}" for p, v in bars.items()} == {
        "Starting position": "1.41", "Race pace and everything else": "-0.32", "Finishing": "0.09"}
    assert _block_with(screen, "close rivals", "1.18"), "the gap to the close rivals (1.18) is not stated"


def test_ac5_gap_to_midfield_split_into_three_parts(screen):
    bars = _split_bar(screen, 0.51)
    assert {p: f"{v:.2f}" for p, v in bars.items()} == {
        "Starting position": "0.51", "Race pace and everything else": "-0.20", "Finishing": "-0.05"}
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


def test_ac5_four_tiles_with_a_comparison_each(screen):
    tiles = {t: _tile(screen, t) for t in ["points per start", "starting position", "q1 gap", "standings"]}
    assert len(screen.metric) == 4
    assert tiles["points per start"].value == "0.83" and "1.18" in tiles["points per start"].delta
    assert tiles["starting position"].value == "1.41" and tiles["starting position"].delta
    assert tiles["q1 gap"].value == "1.25 s" and "0.30 s" in tiles["q1 gap"].delta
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


def test_design_tile_deltas_where_haas_is_worse_show_red(screen):
    """Every tile on screen 1 is a cost, gap or deficit for Haas: none may show green."""
    assert screen.metric, "no number tiles on screen"
    for tile in screen.metric:
        assert tile.delta, f"tile {tile.label!r} has no comparison"
        assert tile.proto.color == MetricProto.RED, (
            f"tile {tile.label!r} ({tile.value}, {tile.delta}) is not red, but Haas is worse there")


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
SCREEN_FIGURES = {"points_gap_split", "points_per_start", "standings_tie_out",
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
    for helper in ["headline", "kpi_row", "split_bar", "ranked_bar", "show"]:
        assert f"charts.{helper}" in called, f"screen 1 never calls charts.{helper}"
