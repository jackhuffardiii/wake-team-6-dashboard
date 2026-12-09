"""Issue #29 (polish): screens 3 to 5 made easier to read and brought in line
with screen 2, Qualifying speed (design.md, screens 3 to 5, as redrawn on
8 December 2026, driven by Simon Malone).

Each test opens the real app in Streamlit's test harness, as a viewer would,
and reads what is on screen. Reconciliation tests check a figure against an
answer rebuilt from raw rows by the helpers in the data-layer tests, never by
the functions in dashboard/metrics.py.

What the tests expect:
  * Race pace (screen 3): a "Gained in the race" tile; one quadrant chart,
    race lap gap across and places gained up, one labelled dot per group,
    Haas in Haas red, dashed lines through the close rivals; one sentence
    that ties the slower race lap to the places Haas gains.
  * Reliability (screen 4): tiles that give the close rivals' figure in
    words; one quadrant chart, mechanical failure rate across and points lost
    per entry up, each dot labelled with its count ("Haas (3 of 24)"); the
    grid-slot chart one click down, as the reason.
  * Pit lane (screen 5): one stopwatch strip, each group's typical stop (the
    mean of its per-race median stop) as a dot on an axis that does not start
    at zero, Haas red, the quickest group purple; inside the expander, the
    race-by-race table, and a Haas row in the per-race time table that says
    it is the baseline.
  * A quadrant chart names its four corners in words; ranked bars give their
    category names room.
"""

import pandas as pd
import pytest

from conftest import open_screen
from dashboard import charts
from dashboard.metrics import pit_stop_time_season
from test_group_speed_pace_finishing import _by_group, _gap_rows, _starts
from test_pit_lane import COMPARISON, _group_of, _stops, _tag
from test_points_gap import _independent_split
from test_reliability import _entries
from test_restructure_screens import _charts_above_expanders, _figures
from test_screen_points import _bars, _block_with, _number, _table, _tile, _unpack

NAMES = {"haas": "Haas", "close_rivals": "Close rivals", "midfield": "Midfield", "top_four": "Top four"}
GROUPS = list(NAMES)


@pytest.fixture(scope="module")
def race_pace(engine):
    return open_screen("race-pace")


@pytest.fixture(scope="module")
def reliability(engine):
    return open_screen("reliability")


@pytest.fixture(scope="module")
def pit_lane(engine):
    return open_screen("pit-lane")


def points(fig) -> dict:
    """A dot chart as {group name: (x, y, color)}; a trailing "(3 of 24)" is not part of the name."""
    import re
    trace = fig.data[0]
    names = [re.sub(r"\s*\(.*\)\s*$", "", str(t)) for t in (trace.text if trace.text is not None else trace.y)]
    colors = trace.marker.color
    return {n: (float(x), y, c) for n, x, y, c in zip(names, _unpack(trace.x), _unpack(trace.y), colors)}


def _quadrant(app) -> dict:
    for fig in _figures(app):
        if fig.data and fig.data[0].type == "scatter" and fig.data[0].text is not None:
            found = points(fig)
            if set(found) == set(NAMES.values()):
                return {"points": found, "fig": fig}
    pytest.fail("no quadrant chart with a labelled dot for each of the four groups")


# ---------------------------------------------------------------------------
# The chart helpers
# ---------------------------------------------------------------------------

def test_ranked_bar_gives_category_names_their_own_margin():
    df = pd.DataFrame({"group": ["Midfield (28 of 144)", "Haas (3 of 24)"], "rate": [0.194, 0.125]})
    fig = charts.ranked_bar(df, "group", "rate", kind="percent", highlight="Haas (3 of 24)")
    assert fig.layout.yaxis.automargin is True


QUAD = pd.DataFrame({"group": ["Haas", "Close rivals", "Midfield", "Top four"],
                     "x": [2.5, 1.9, 2.7, 0.7], "y": [1.65, 1.58, 2.2, 0.16]})
CORNERS = {"top_left": "quicker, gains more", "top_right": "slower, gains more",
           "bottom_left": "quicker, gains less", "bottom_right": "slower, gains less"}


def test_quadrant_draws_one_labelled_dot_per_item_haas_red():
    fig = charts.quadrant(QUAD, "group", "x", "y", x_title="Lap gap", y_title="Places gained",
                          reference="Close rivals", corners=CORNERS, x_kind="seconds", y_kind="points")
    found = points(fig)
    assert set(found) == set(QUAD["group"])
    assert str(found["Haas"][2]).upper() == charts.ACCENT
    assert all(str(c).upper() != charts.ACCENT for n, (_, _, c) in found.items() if n != "Haas")


def test_quadrant_crosses_at_the_reference_and_names_its_corners():
    fig = charts.quadrant(QUAD, "group", "x", "y", x_title="Lap gap", y_title="Places gained",
                          reference="Close rivals", corners=CORNERS, x_kind="seconds", y_kind="points")
    lines = [s for s in fig.layout.shapes if s.line.dash == "dash"]
    assert any(s.x0 == s.x1 == 1.9 for s in lines), "a dashed line through the close rivals' x"
    assert any(s.y0 == s.y1 == 1.58 for s in lines), "a dashed line through the close rivals' y"
    texts = {a.text.replace("<br>", " ") for a in fig.layout.annotations}  # corners sit on two lines (narrow windows)
    assert set(CORNERS.values()) <= texts


def test_quadrant_shows_no_tick_below_zero_when_no_value_is():
    df = pd.DataFrame({"group": ["Haas", "Close rivals", "Midfield", "Top four"],
                       "rate": [0.125, 0.097, 0.194, 0.094], "lost": [0.07, 0.19, 0.15, 0.92]})
    fig = charts.quadrant(df, "group", "rate", "lost", x_title="Failure rate", y_title="Points lost",
                          reference="Close rivals", corners=CORNERS, x_kind="percent", y_kind="points")
    assert fig.layout.yaxis.range[0] < 0, "the axis keeps room below the dots for the corner words"
    assert min(fig.layout.yaxis.tickvals) >= 0 and min(fig.layout.xaxis.tickvals) >= 0


def test_stopwatch_does_not_start_at_zero_and_marks_haas_and_the_quickest():
    df = pd.DataFrame({"group": ["Haas", "Close rivals", "Midfield", "Top four"],
                       "s": [24.72, 23.22, 23.43, 22.84]})
    fig = charts.stopwatch(df, "group", "s", highlight="Haas")
    assert fig.layout.xaxis.range[0] > 20, "the strip is zoomed in on the stop times"
    found = points(fig)
    assert str(found["Haas"][2]).upper() == charts.ACCENT
    assert str(found["Top four"][2]).upper() == charts.PURPLE


# ---------------------------------------------------------------------------
# Screen 3: race pace
# ---------------------------------------------------------------------------

def test_race_pace_has_one_chart_above_the_detail(race_pace):
    assert _charts_above_expanders(race_pace.main) == 1


def test_race_pace_quadrant_reconciles_to_raw_rows(race_pace, engine):
    found = _quadrant(race_pace)["points"]
    lap = _by_group(_gap_rows(engine, "fastest_lap", "time_millis", 12), "gap")
    starts = _starts(engine, 12)
    gained = _by_group(starts[starts["pos"].notna()], "gained")
    for g, name in NAMES.items():
        x, y, _ = found[name]
        assert x == pytest.approx(float(lap[g]), abs=1e-9), (name, "lap gap")
        assert float(y) == pytest.approx(float(gained[g]), abs=1e-9), (name, "places gained")
    assert f"{found['Haas'][1]:.2f}" == "1.65" and f"{found['Haas'][0]:.2f}" == "2.51"


def test_race_pace_quadrant_haas_red_and_crossed_at_close_rivals(race_pace):
    q = _quadrant(race_pace)
    assert str(q["points"]["Haas"][2]).upper() == charts.ACCENT
    x, y, _ = q["points"]["Close rivals"]
    lines = [s for s in q["fig"].layout.shapes if s.line.dash == "dash"]
    assert any(s.x0 == s.x1 == pytest.approx(x) for s in lines)
    assert any(s.y0 == s.y1 == pytest.approx(float(y)) for s in lines)


def test_race_pace_gain_tile_reconciles(race_pace, engine):
    pace = _independent_split(engine)[0]["close_rivals"]["pace"]
    tile = _tile(race_pace, "gained in the race")
    assert pace < 0, "at round 12 Haas is ahead on race pace"
    assert tile.value == f"{-pace:.2f}"
    assert "per start" in tile.delta.lower()
    assert _block_with(race_pace, "each tile compares haas with its close rivals"), (
        "tiles keep short comparisons, so the note under the headline names the close rivals once")


def test_race_pace_lap_tile_subtracts_the_numbers_on_screen(race_pace, engine):
    """2.51 s and 1.90 s on screen must read as 0.61 s slower, not 0.60."""
    lap = _by_group(_gap_rows(engine, "fastest_lap", "time_millis", 12), "gap")
    shown = round(lap["haas"], 2) - round(lap["close_rivals"], 2)
    assert _tile(race_pace, "race lap gap").delta == f"{shown:.2f} s slower"
    assert _tile(race_pace, "race lap gap").delta == "0.61 s slower"


def test_race_pace_says_places_gained_favours_the_back_of_the_grid(race_pace):
    assert _block_with(race_pace, "further back", "more cars to pass"), (
        "a caveat should say cars that start further back have more cars to pass")


def test_race_pace_sentence_ties_slower_lap_to_places_and_points(race_pace, engine):
    split = _independent_split(engine)[0]
    lap = _by_group(_gap_rows(engine, "fastest_lap", "time_millis", 12), "gap")
    slower = round(lap["haas"], 2) - round(lap["close_rivals"], 2)
    block = _block_with(race_pace, "slower", f"{slower:.2f}", "1.65",
                        f"{-split['close_rivals']['pace']:.2f}", f"{-split['midfield']['pace']:.2f}")
    assert block, ("one sentence should say Haas's race lap is "
                   f"{slower:.2f} s slower, yet it gains 1.65 places and is worth "
                   f"{-split['close_rivals']['pace']:.2f} and {-split['midfield']['pace']:.2f} points per start")


# ---------------------------------------------------------------------------
# Screen 4: reliability
# ---------------------------------------------------------------------------

def _raw_reliability(engine):
    rows = _entries(engine)
    return {NAMES[k]: {"entries": len(v), "mechanical": int(v["mechanical"].sum()),
                       "lost": v["lost"].sum() / len(v)}
            for k, v in rows.groupby("g") if k in NAMES}


def test_reliability_tiles_give_the_close_rivals_figure_in_words(reliability):
    mech = _tile(reliability, "mechanical failures")
    lost = _tile(reliability, "points lost")
    assert mech.value == "12.5%" and mech.delta == "Close rivals 9.7%"
    assert lost.value == "0.07" and lost.delta == "Close rivals 0.19"


def test_reliability_tiles_reconcile_to_raw_rows(reliability, engine):
    raw = _raw_reliability(engine)
    haas, close = raw["Haas"], raw["Close rivals"]
    assert _tile(reliability, "mechanical failures").delta == f"Close rivals {close['mechanical'] / close['entries']:.1%}"
    assert _tile(reliability, "points lost").value == f"{haas['lost']:.2f}"
    assert _tile(reliability, "points lost").delta == f"Close rivals {close['lost']:.2f}"


def test_reliability_failure_count_tile_warns_of_a_small_sample(reliability, engine):
    haas = _raw_reliability(engine)["Haas"]
    tile = _tile(reliability, "haas failures")
    assert tile.value == f"{haas['mechanical']} of {haas['entries']}"
    assert f"{(haas['mechanical'] + 1) / haas['entries']:.1%}" in tile.delta, tile.delta
    assert tile.value == "3 of 24" and "16.7%" in tile.delta


def test_reliability_has_one_chart_above_the_detail(reliability):
    assert _charts_above_expanders(reliability.main) == 1


def test_reliability_quadrant_reconciles_to_raw_rows(reliability, engine):
    q = _quadrant(reliability)
    raw = _raw_reliability(engine)
    labels = [str(t) for t in q["fig"].data[0].text]
    for name, r in raw.items():
        x, y, _ = q["points"][name]
        assert x == pytest.approx(r["mechanical"] / r["entries"], abs=1e-9), (name, "failure rate")
        assert float(y) == pytest.approx(r["lost"], abs=1e-9), (name, "points lost")
        assert f"{name} ({r['mechanical']} of {r['entries']})" in labels


def test_reliability_quadrant_haas_red_and_corners_in_words(reliability):
    q = _quadrant(reliability)
    assert str(q["points"]["Haas"][2]).upper() == charts.ACCENT
    texts = " ".join(str(a.text) for a in q["fig"].layout.annotations).lower()
    assert "breaks down more" in texts and "costs less" in texts


def test_grid_slot_chart_is_one_click_down(reliability):
    inside = [_bars(f) for f in _figures(reliability)]
    assert any(f"{b.get('Top four', 0):.2f}" == "10.96" for b in inside), "grid-slot chart missing"
    assert _block_with(reliability, "why"), "the grid-slot section should say it explains why"


# ---------------------------------------------------------------------------
# Screen 5: pit lane
# ---------------------------------------------------------------------------

def _independent_stop_time(engine, rnd=12) -> dict:
    """Each group's mean of its per-race median stop, in seconds; Haas over the
    races where it stopped, each group over the races where it and Haas both did."""
    s = _tag(_stops(engine, rnd), _group_of(engine, rnd))
    med = s.groupby(["race_id", "g"])["ms"].median().unstack("g") / 1000
    out = {"haas": med["haas"].dropna().mean()}
    for g in COMPARISON:
        out[g] = med[["haas", g]].dropna()[g].mean()
    return out


@pytest.mark.parametrize("rnd", [1, 6, 12])
def test_stop_time_season_reconciles_to_raw_stops(engine, rnd):
    want = _independent_stop_time(engine, rnd)
    got = pit_stop_time_season(engine, through_round=rnd).set_index("group")["stop_seconds"]
    assert list(got.index) == ["haas", *COMPARISON]
    for g, v in want.items():
        assert got[g] == pytest.approx(v, abs=1e-6), g


def _stopwatch(app) -> dict:
    for fig in _figures(app):
        if fig.data and fig.data[0].type == "scatter":
            found = points(fig)
            if set(found) == set(NAMES.values()) and all(15 < x < 40 for x, _, _ in found.values()):
                return {"points": found, "fig": fig}
    pytest.fail("no stopwatch strip of stop times for the four groups")


def test_pit_lane_has_one_stopwatch_of_stop_times(pit_lane, engine):
    assert _charts_above_expanders(pit_lane.main) == 1
    q = _stopwatch(pit_lane)
    want = _independent_stop_time(engine)
    for g, name in NAMES.items():
        assert q["points"][name][0] == pytest.approx(want[g], abs=1e-6), name
    assert f"{q['points']['Haas'][0]:.2f}" == "24.72"
    assert q["fig"].layout.xaxis.range[0] > 20, "the axis is zoomed in, so the gaps show"


def test_pit_lane_stop_times_differ_by_the_tile_gaps(pit_lane):
    found = _stopwatch(pit_lane)["points"]
    for g in COMPARISON:
        tile = _tile(pit_lane, f"vs {NAMES[g].lower()}")
        assert f"{found['Haas'][0] - found[NAMES[g]][0]:+.2f}" in tile.value.replace(" s", ""), (g, tile.value)


def test_pit_lane_haas_red_and_quickest_purple(pit_lane):
    found = _stopwatch(pit_lane)["points"]
    assert str(found["Haas"][2]).upper() == charts.ACCENT
    quickest = min(found, key=lambda n: found[n][0])
    assert str(found[quickest][2]).upper() == charts.PURPLE


def _squares(app):
    for fig in _figures(app):
        if fig.data and fig.data[0].type == "heatmap":
            return fig
    pytest.fail("no sector squares on screen 5")


def test_pit_lane_sector_squares_reconcile(pit_lane, engine):
    from test_pit_lane import _expected_stop_gap
    want = _expected_stop_gap(engine)
    trace = _squares(pit_lane).data[0]
    rows, rounds = list(trace.y), [int(r) for r in trace.x]
    assert rows == [f"vs {NAMES[g].lower()}" for g in COMPARISON]
    assert rounds == list(range(1, 13))
    for i, g in enumerate(COMPARISON):
        got = want[want["group"] == g]
        shown = dict(zip(rounds, trace.customdata[i]))
        codes = dict(zip(rounds, trace.z[i]))
        for rnd, gap in zip(got["round"], got["gap"]):
            assert shown[rnd] == pytest.approx(gap, abs=1e-6), (g, rnd)
            assert codes[rnd] == (1 if gap > 0 else -1), (g, rnd, "slower is 1, faster is -1")


def test_pit_lane_squares_slower_yellow_faster_purple(pit_lane):
    trace = _squares(pit_lane).data[0]
    scale = {round(float(stop), 2): str(color).upper() for stop, color in trace.colorscale}
    assert scale[1.0] == charts.YELLOW and scale[0.0] == charts.PURPLE
    assert charts.ACCENT not in scale.values(), "red marks Haas, never a loss"


def test_pit_lane_squares_headline_counts_slower_races(pit_lane, engine):
    from test_pit_lane import _expected_stop_gap
    want = _expected_stop_gap(engine)
    close = want[want["group"] == "close_rivals"]
    slower = int((close["gap"] > 0).sum())
    assert _block_with(pit_lane, f"slower than its close rivals in {slower} of {len(close)} races")


def test_pit_lane_notes_that_gaps_come_before_rounding(pit_lane):
    assert _block_with(pit_lane, "before rounding"), (
        "24.72 s minus 23.43 s reads 1.29 while the tile says 1.30: a note should say gaps are worked out before rounding")


def test_pit_lane_haas_row_says_it_is_the_baseline(pit_lane):
    table = _table(pit_lane, "Stops per classified car").set_index("Group")
    assert "—" not in table.loc["Haas", "Pit-lane time per race gap"]
    assert "baseline" in table.loc["Haas", "Pit-lane time per race gap"].lower()


def test_pit_lane_says_why_fewer_races_in_the_time_table(pit_lane):
    assert _block_with(pit_lane, "11 races", "classified"), (
        "the note should say the per-race time gap covers 11 races, those with a classified Haas car")
