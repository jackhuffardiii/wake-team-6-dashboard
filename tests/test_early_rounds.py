"""PR #47 review findings 1 to 7 (decided by Jack Huffard, 7 December 2026).

Every other screen test opens the default view, round 12, where every sign
points the expected way. Early in 2026 it does not: through round 4 Haas
outscores its close rivals, breakdowns are a gain for Haas at rounds 2 to 5,
Haas is quicker in Q1 at round 4, and its stops beat the close rivals' and
the midfield's at round 1. These tests open those rounds and read what a
viewer would.

What the tests expect:
  * no headline on any screen states a negative number of points or seconds
    ("score -1.57 more", "only -0.57 of the -1.57 gap", "-0.01 s a lap off");
    a direction word carries the sign instead;
  * the starting position tile says "largest part" only when it is;
  * bars that can run left of zero (screen 5) are drawn from a zero line;
  * only Haas is filled Haas red: the close rivals bars on screens 3 and 5
    are not;
  * screen 5's table gives the counts AC-13 and AC-14 ask for: "over 11
    races", "Haas losing more/less", "32 stops in 20 classified starts".
"""

import re

import pytest

from conftest import open_screen
from test_restructure_screens import _chart_with
from test_screen_points import _figures, _table, _tile

NEGATIVE = re.compile(r"(?<![\w.])[-−]\d")
ACCENT = "#e6002d"


def _headlines(app) -> list[str]:
    return [str(s.value) for s in app.subheader]


@pytest.mark.parametrize("page,rnd", [("points", 1), ("points", 2), ("points", 4),
                                      ("speed", 4), ("reliability", 2), ("reliability", 4),
                                      ("race-pace", 2), ("pit-lane", 1)])
def test_no_headline_states_a_negative_number(engine, page, rnd):
    app = open_screen(page, rnd)
    bad = [h for h in _headlines(app) if NEGATIVE.search(h)]
    assert not bad, f"{page} at round {rnd}: headlines with a negative number: {bad}"


def test_starting_position_tile_says_largest_part_only_when_it_is(engine):
    """At round 1 finishing, not starting position, is the largest part."""
    tile = _tile(open_screen("points", 1), "starting position cost")
    assert "largest" not in tile.delta.lower(), tile.delta


def test_screen_5_bars_run_from_a_zero_line_when_haas_is_faster(engine):
    app = open_screen("pit-lane", 1)
    bars = _chart_with(app, {"Close rivals", "Midfield", "Top four"})
    assert min(bars.values()) < 0, "round 1 should have a negative per-stop gap"
    fig = next(f for f in _figures(app) if {str(y) for y in f.data[0].y} == set(bars))
    assert any(s.type == "line" and s.x0 == 0 and s.x1 == 0 for s in fig.layout.shapes), (
        "a chart with negative bars needs its zero line")


@pytest.mark.parametrize("page,labels", [("race-pace", {"Close rivals", "Midfield"}),
                                         ("pit-lane", {"Close rivals", "Midfield", "Top four"})])
def test_only_haas_is_filled_haas_red(engine, page, labels):
    app = open_screen(page)
    _chart_with(app, labels)
    fig = next(f for f in _figures(app) if {str(y) for y in f.data[0].y} == labels)
    colors = dict(zip(map(str, fig.data[0].y), fig.data[0].marker.color))
    assert all(str(c).lower() != ACCENT for c in colors.values()), colors


def test_ac13_and_ac14_screen_5_table_gives_the_counts(engine):
    table = _table(open_screen("pit-lane"), "Stops per classified car").set_index("Group")
    gap = table["Pit-lane time per race gap"]
    assert "over 11 races" in gap["Close rivals"] and "losing more" in gap["Close rivals"]
    assert "over 11 races" in gap["Midfield"] and "losing less" in gap["Midfield"]
    assert "losing more" in gap["Top four"]
    stops = table["Stops per classified car"]
    for group, (n, of) in {"Haas": (32, 20), "Close rivals": (99, 64),
                           "Midfield": (180, 109), "Top four": (144, 82)}.items():
        assert f"{n} stops in {of} classified starts" in stops[group], (group, stops[group])
