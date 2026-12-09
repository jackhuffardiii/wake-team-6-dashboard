"""Issue #46: the five answer-first screens (spec "Screens and interactions";
AC-11 to AC-14, AC-26, AC-28 to AC-32; design.md screens 1 to 5).

Each test opens the real app in Streamlit's test harness, as a viewer would,
and reads what is on screen. Acceptance tests check the figures spec.md
gives. Reconciliation tests check a figure on screen against an independent
answer built from raw rows by the helpers in the data-layer tests, never by
the functions in dashboard/metrics.py.

What the tests expect (design.md):
  * five screens in this order, with these addresses: "Where the points go"
    (points), "Qualifying speed" (speed), "Race pace" (race-pace),
    "Reliability" (reliability), "Pit lane" (pit-lane);
  * on every screen, the "Through round" slider in the sidebar and at most
    two charts outside expanders;
  * screen 1: a split bar of four parts, "Starting position", "Race pace and
    everything else", "Breakdowns" and "Crashes", against the close rivals;
    inside an expander, the same against the midfield with a fifth part,
    "No reason given"; a note with the pit-lane gap per stop; the climb
    arrows: one Plotly trace per climb, named like "Haas 2017 to 2018", with
    x = [start position, finish position], Haas's in Haas red (#E6002D),
    and an annotation at the climb's row (y = its name) giving its cause;
  * screen 2: ranked bars of Q1 gap (four groups) and count bars labelled
    "Q1 gap", "Finishing rate", "Pit stops", "Mechanical failure rate";
  * screen 3: the race pace part against the close rivals and the midfield,
    in one sentence under a quadrant chart (#29, approved by Simon Malone,
    8 December 2026);
  * screen 5: the per-stop gap season mean on three tiles, "Per stop vs close
    rivals" and so on; inside an expander, a race-by-race table with a
    "Round" column and a column per group ("vs close rivals"), and a table
    with a "Group" column, a "Pit-lane time per race gap" column and a
    "Stops per classified car" column (#29, approved by Simon Malone).
"""

import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from streamlit.testing.v1.element_tree import Expander

from conftest import open_screen, scalar
from test_climb_ranks import MEASURES, WINDOWS, _independent_best, _independent_rank
from test_finishing_split import _independent as _independent_finishing
from test_group_speed_pace_finishing import _by_group, _gap_rows
from test_pit_lane import _expected_stop_gap
from test_points_gap import _independent_split
from test_reliability import _entries
from test_screen_points import _bars, _block_with, _figures, _number, _table, _tile, _unpack

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["points", "speed", "race-pace", "reliability", "pit-lane"]
TITLES = ["where the points go", "qualifying speed", "race pace", "reliability", "pit lane"]
NAMES = {"haas": "Haas", "close_rivals": "Close rivals", "midfield": "Midfield", "top_four": "Top four"}
CAUSE_LABEL = {"q1_gap": "Q1 gap", "finishing_rate": "Finishing rate",
               "pit_stops": "Pit stops", "mechanical_rate": "Mechanical failure rate"}
HAAS_RED = "#e6002d"

# The six turnaround climbs (spec "Turnaround climbs"): name on screen to
# (constructor, year) at the start and at the finish.
TURNAROUNDS = {
    "Red Bull 2006 to 2007": (("red-bull", 2006), ("red-bull", 2007)),
    "Williams 2006 to 2007": (("williams", 2006), ("williams", 2007)),
    "Renault 2009 to 2010": (("renault", 2009), ("renault", 2010)),
    "Haas 2017 to 2018": (("haas", 2017), ("haas", 2018)),
    "Racing Point 2019 to 2020": (("racing-point", 2019), ("racing-point", 2020)),
    "Aston Martin 2022 to 2023": (("aston-martin", 2022), ("aston-martin", 2023)),
}


def _open(page: str, rnd: int | None = None):
    return open_screen(page, rnd)


class _Screens(dict):
    """Each screen in the default view, opened the first time a test asks for it."""

    def __missing__(self, page):
        self[page] = _open(page)
        return self[page]


@pytest.fixture(scope="module")
def screens(engine):
    return _Screens()


def _slider(app):
    found = [s for s in app.sidebar.slider if s.label == "Through round"]
    assert len(found) == 1, f"expected one 'Through round' slider in the sidebar, found {len(found)}"
    return found[0]


def _charts_above_expanders(node) -> int:
    if isinstance(node, Expander):
        return 0
    if getattr(node, "type", "") == "plotly_chart":
        return 1
    return sum(_charts_above_expanders(c) for c in getattr(node, "children", {}).values())


def _chart_with(app, labels: set) -> dict:
    """The bar chart whose labels are exactly `labels`, as {label: value}."""
    seen = []
    for fig in _figures(app):
        if fig.data and getattr(fig.data[0], "orientation", None) == "h":
            bars = _bars(fig)
            seen.append(bars)
            if set(bars) == labels:
                return bars
    pytest.fail(f"no bar chart on screen has the labels {sorted(labels)}; charts found: {seen}")


def _charts_with(app, labels: set) -> list[dict]:
    return [b for fig in _figures(app) if fig.data and getattr(fig.data[0], "orientation", None) == "h"
            for b in [_bars(fig)] if set(b) == labels]


def _split(app, parts: set, starting_position: float) -> dict:
    for bars in _charts_with(app, parts):
        if abs(bars["Starting position"] - starting_position) < 0.005:
            return bars
    pytest.fail(f"no split bar with parts {sorted(parts)} starts at {starting_position:.2f}")


def _climb_figure(app):
    for fig in _figures(app):
        names = {t.name for t in fig.data}
        if set(TURNAROUNDS) <= names:
            return fig
    pytest.fail("no climb-arrow chart on screen with a trace for each of the six turnaround climbs")


def _pairs(values) -> list[float]:
    return [float(v) for v in _unpack(values)]


FOUR_PARTS = {"Starting position", "Race pace and everything else", "Breakdowns", "Crashes"}
FIVE_PARTS = FOUR_PARTS | {"No reason given"}


# ---------------------------------------------------------------------------
# Every screen
# ---------------------------------------------------------------------------

def test_navigation_reaches_five_screens_in_points_order(engine):
    def page():
        import runpy
        import streamlit as st

        real = st.navigation

        def record(pages, *args, **kwargs):
            flat = [p for v in pages.values() for p in v] if isinstance(pages, dict) else list(pages)
            # the hidden entry that serves /cover is not a menu item (#64)
            st.session_state["_pages"] = [(p.title, p.url_path or "cover") for p in flat if p.visibility != "hidden"]
            return real(pages, *args, **kwargs)

        st.navigation = record
        try:
            runpy.run_path("streamlit_app.py", run_name="__main__")
        finally:
            st.navigation = real

    app = AppTest.from_function(page, default_timeout=180).run()
    pages = app.session_state["_pages"] if "_pages" in app.session_state else []
    # The cover opens the app (#31, Make it yours), then the five screens in order.
    assert [p for _, p in pages] == ["cover"] + PAGES, f"screens and addresses found: {pages}"
    for (title, _), wanted in zip(pages[1:], TITLES):
        assert wanted in title.lower(), f"screen {title!r} should be about {wanted!r}"


@pytest.mark.parametrize("page", PAGES)
def test_every_screen_has_the_slider_and_at_most_two_charts_above_expanders(screens, page):
    app = screens[page]
    _slider(app)
    above = _charts_above_expanders(app.main)
    # Make it yours: screen 2 leads with the starting grid above its two bar
    # charts; approved by Jack Huffard, 7 December 2026.
    most = 3 if page == "speed" else 2
    assert 1 <= above <= most, f"{page}: {above} charts outside expanders (design.md: at most {most})"
    assert app.expander, f"{page}: detail should sit one click down, in an expander"


# ---------------------------------------------------------------------------
# AC-28: screen 1 splits finishing into breakdowns and crashes
# ---------------------------------------------------------------------------

def test_ac28_screen_1_four_parts_against_close_rivals(screens):
    bars = _split(screens["points"], FOUR_PARTS, 1.41)
    assert {k: round(v, 2) for k, v in bars.items()} == {
        "Starting position": 1.41, "Race pace and everything else": -0.32,
        "Breakdowns": 0.07, "Crashes": 0.03}
    assert sum(bars.values()) == pytest.approx(1.18, abs=0.01)


def test_ac28_screen_1_five_parts_against_midfield_one_click_down(screens):
    bars = _split(screens["points"], FIVE_PARTS, 0.51)
    assert {k: round(v, 2) for k, v in bars.items()} == {
        "Starting position": 0.51, "Race pace and everything else": -0.20,
        "Breakdowns": -0.05, "Crashes": 0.01, "No reason given": -0.01}
    assert sum(bars.values()) == pytest.approx(0.26, abs=0.01)


@pytest.mark.parametrize("rnd", [6, 12])
def test_ac28_screen_1_split_reconciles_to_result_rows(engine, rnd):
    app = _open("points", rnd)
    split, *_ = _independent_split(engine, rnd=rnd)
    finish = _independent_finishing(engine, rnd)
    w = split["close_rivals"]
    bars = _split(app, FOUR_PARTS, w["start"])
    assert bars["Race pace and everything else"] == pytest.approx(w["pace"], abs=1e-6)
    assert bars["Breakdowns"] == pytest.approx(finish[("close_rivals", "breakdowns")], abs=1e-6)
    assert bars["Crashes"] == pytest.approx(finish[("close_rivals", "crashes")], abs=1e-6)


# ---------------------------------------------------------------------------
# AC-29: the pit-lane gap as a note on screen 1
# ---------------------------------------------------------------------------

def test_ac29_screen_1_note_gives_pit_lane_gap_per_stop(screens):
    note = _block_with(screens["points"], "1.50 s", "pit")
    assert note, "screen 1 should carry one note giving the 1.50 s per-stop gap to the close rivals"
    assert "slower" in note.lower()


# ---------------------------------------------------------------------------
# AC-31: the six turnaround climbs on screen 1
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def independent_causes(engine) -> dict:
    """{(climb, from_year): set of causes that changed most}, from the race-data rebuild."""
    out = {}
    for climb, a, b in WINDOWS:
        change = {m: _independent_rank(engine, climb, a, a, m) - _independent_rank(engine, climb, b, a, m)
                  for m in MEASURES}
        out[(climb, a)] = _independent_best(change)
    return out


def test_ac31_six_climbs_from_start_to_finish_position(engine, screens):
    fig = _climb_figure(screens["points"])
    for name, ((c0, y0), (c1, y1)) in TURNAROUNDS.items():
        trace = next(t for t in fig.data if t.name == name)
        start = scalar(engine, 'SELECT "position_number" FROM "season_constructor_standing" '
                               'WHERE "constructor_id" = :c AND "year" = :y', {"c": c0, "y": y0})
        finish = scalar(engine, 'SELECT "position_number" FROM "season_constructor_standing" '
                                'WHERE "constructor_id" = :c AND "year" = :y', {"c": c1, "y": y1})
        xs = _pairs(trace.x)
        assert (xs[0], xs[-1]) == (start, finish), f"{name}: arrow runs {xs}, standings say {start} to {finish}"
    assert len([t for t in fig.data if t.name and re.search(r"\d{4} to \d{4}", t.name)]) == 6


def test_ac31_haas_climb_in_haas_red_and_no_other(screens):
    fig = _climb_figure(screens["points"])

    def colour(t):
        line = getattr(t, "line", None)
        marker = getattr(t, "marker", None)
        return str((line and line.color) or (marker and marker.color) or "").lower()

    for t in fig.data:
        if t.name in TURNAROUNDS:
            assert (colour(t) == HAAS_RED) == (t.name == "Haas 2017 to 2018"), (t.name, colour(t))


def test_ac31_each_climb_labelled_with_its_cause(screens, independent_causes):
    fig = _climb_figure(screens["points"])
    at_row = {str(a.y): str(a.text).lower() for a in fig.layout.annotations}
    for name in TURNAROUNDS:
        team, a = name.rsplit(" ", 3)[0], int(name.split()[-3])
        causes = independent_causes[(team, a)]
        label = at_row.get(name, "")
        for cause in causes:
            assert CAUSE_LABEL[cause].lower() in label, f"{name}: label {label!r} should name {CAUSE_LABEL[cause]}"


def test_ac31_headline_six_teams_and_qualifying_in_4_of_6(screens):
    app = screens["points"]
    assert _block_with(app, "six", "4 of the 6"), "headline: six teams have done it; qualifying speed in 4 of the 6"
    assert _block_with(app, "rules reset"), "note: 2026 brought a major rules reset"


def test_ac31_slider_does_not_move_the_climbs(engine):
    fig = _climb_figure(_open("points", 6))
    haas = next(t for t in fig.data if t.name == "Haas 2017 to 2018")
    assert (_pairs(haas.x)[0], _pairs(haas.x)[-1]) == (8, 5)


# ---------------------------------------------------------------------------
# AC-30: screen 2, Q1 gap beside the climbs counted by cause
# ---------------------------------------------------------------------------

def test_ac30_screen_2_q1_gap_by_group(screens):
    bars = _chart_with(screens["speed"], set(NAMES.values()))
    assert {k: round(v, 2) for k, v in bars.items()} == {
        "Haas": 1.25, "Close rivals": 0.95, "Midfield": 1.54, "Top four": 0.39}


def test_ac30_screen_2_climbs_counted_by_cause(screens):
    bars = _chart_with(screens["speed"], set(CAUSE_LABEL.values()))
    assert bars == {"Q1 gap": 8, "Finishing rate": 3, "Pit stops": 2, "Mechanical failure rate": 1}


def test_ac30_count_reconciles_to_race_data_rebuild(screens, independent_causes):
    bars = _chart_with(screens["speed"], set(CAUSE_LABEL.values()))
    for cause, label in CAUSE_LABEL.items():
        assert bars[label] == sum(cause in best for best in independent_causes.values()), label


# ---------------------------------------------------------------------------
# Screen 3: the race pace part
# ---------------------------------------------------------------------------

def test_screen_3_race_pace_part_against_close_rivals_and_midfield(screens):
    block = _block_with(screens["race-pace"], "0.32", "close rivals", "0.20", "midfield")
    assert block, "a sentence should give the race pace part: 0.32 on the close rivals, 0.20 on the midfield"


# ---------------------------------------------------------------------------
# Screen 5: pit lane (AC-11 to AC-14, AC-26)
# ---------------------------------------------------------------------------

def _gap_tiles(app) -> dict:
    return {NAMES[g]: _number(_tile(app, f"vs {NAMES[g].lower()}").value)
            for g in ("close_rivals", "midfield", "top_four")}


def test_ac11_screen_5_per_stop_gap_season_mean(screens):
    tiles = _gap_tiles(screens["pit-lane"])
    assert tiles == {"Close rivals": 1.50, "Midfield": 1.30, "Top four": 1.88}
    assert all(v > 0 for v in tiles.values()), "Haas is slower than all three groups"


def test_ac11_screen_5_race_by_race_squares_reconcile(engine, screens):
    """One square per race and group since #29 (approved by Simon Malone): each
    square's value is that race's per-stop gap."""
    want = _expected_stop_gap(engine)
    trace = next(f.data[0] for f in _figures(screens["pit-lane"]) if f.data and f.data[0].type == "heatmap")
    rows, rounds = list(trace.y), [int(r) for r in trace.x]
    for gid in ("close_rivals", "midfield", "top_four"):
        i = rows.index(f"vs {NAMES[gid].lower()}")
        shown = dict(zip(rounds, trace.customdata[i]))
        got = want[want["group"] == gid]
        assert [shown[r] for r in got["round"]] == pytest.approx(list(got["gap"]), abs=1e-6), gid


def test_ac12_and_ac26_screen_5_notes(screens):
    app = screens["pit-lane"]
    assert _block_with(app, "driving through the lane"), "AC-12 note missing"
    assert _block_with(app, "swings", "number of stops"), "AC-26 note missing"


def test_ac13_and_ac14_screen_5_table_one_click_down(screens):
    table = _table(screens["pit-lane"], "Stops per classified car").set_index("Group")
    gap = table["Pit-lane time per race gap"]
    assert [round(_number(gap[g]), 2) for g in ("Close rivals", "Midfield", "Top four")] == [4.50, -0.05, 0.13]
    stops = table["Stops per classified car"]
    assert [round(_number(stops[g]), 2) for g in NAMES.values()] == [1.60, 1.55, 1.65, 1.76]


# ---------------------------------------------------------------------------
# AC-32: the slider changes every 2026 figure on all five screens
# ---------------------------------------------------------------------------

RND = 6


def test_ac32_screen_2_follows_the_slider(engine):
    want = _by_group(_gap_rows(engine, "qualifying_result", "q1_millis", RND), "gap")
    bars = _chart_with(_open("speed", RND), set(NAMES.values()))
    for gid, label in NAMES.items():
        assert bars[label] == pytest.approx(float(want[gid]), abs=1e-6), label


def test_ac32_screen_3_follows_the_slider(engine):
    split, *_ = _independent_split(engine, rnd=RND)
    app = _open("race-pace", RND)
    close, mid = split["close_rivals"]["pace"], split["midfield"]["pace"]
    assert _tile(app, "in the race").value == f"{abs(close):.2f}"
    assert _block_with(app, f"{abs(close):.2f}", "close rivals", f"{abs(mid):.2f}", "midfield")


def test_ac32_screen_4_follows_the_slider(engine):
    e = _entries(engine, RND)
    haas = e[e["g"] == "haas"]
    want = haas["mechanical"].mean()
    app = _open("reliability", RND)
    # The failure rate is the across axis of screen 4's quadrant chart since #29
    # (approved by Simon Malone); each dot's text names its group.
    found = [float(v) for fig in _figures(app) if fig.data and fig.data[0].text is not None
             for t, v in zip(fig.data[0].text, _unpack(fig.data[0].x)) if str(t).startswith("Haas")]
    assert any(v == pytest.approx(want, abs=1e-6) for v in found), f"Haas failure rate {want} not on screen 4: {found}"


def test_ac32_screen_5_follows_the_slider(engine):
    want = _expected_stop_gap(engine, RND).groupby("group")["gap"].mean()
    tiles = _gap_tiles(_open("pit-lane", RND))
    for gid in ("close_rivals", "midfield", "top_four"):
        assert tiles[NAMES[gid]] == pytest.approx(round(float(want[gid]), 2), abs=1e-9), gid
