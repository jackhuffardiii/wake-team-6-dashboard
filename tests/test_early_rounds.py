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
  * where Haas's stops beat a group's (screen 5, round 1), its tile says
    "Haas faster" and the stop-time chart puts Haas below that group (the
    gap bars that ran from a zero line went in #29, approved by Simon Malone);
  * only Haas is filled Haas red on screen 5's stop-time chart (screen 3 has
    no chart above the detail since #29);
  * screen 5's table gives the counts AC-13 and AC-14 ask for: "over 11
    races", "Haas spends more/less", "32 stops in 20 classified starts".
"""

import re

import pytest

from conftest import open_screen
from test_restructure_screens import _chart_with
from test_screen_points import _figures, _table, _tile

NEGATIVE = re.compile(r"(?<![\w.])[-−]\d")
ACCENT = "#e6002d"
NAMES = {"haas": "Haas", "close_rivals": "Close rivals", "midfield": "Midfield", "top_four": "Top four"}


def _stopwatch(app) -> dict:
    """Screen 5's stopwatch strip (#29): {group: (seconds, label, color)}."""
    from test_clarity_screens import points
    for fig in _figures(app):
        if fig.data and fig.data[0].type == "scatter" and fig.data[0].text is None:
            found = points(fig)
            if set(found) == set(NAMES.values()):
                return found
    pytest.fail("no stopwatch strip of stop times on screen 5")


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
    """Changed in #60: parts are compared by absolute size, not signed value.

    Changed again for AC-33: at round 1 the tile is replaced by a note, so the
    check moves to round 5, where starting position is the largest part."""
    assert "starting position cost" not in [m.label.lower() for m in open_screen("points", 1).metric]
    tile = _tile(open_screen("points", 5), "starting position cost")
    assert tile.delta.lower() == "largest part", tile.delta


def test_screen_5_says_haas_faster_where_its_stops_beat_a_group(engine):
    app = open_screen("pit-lane", 1)
    bars = {name: x for name, (x, _, _) in _stopwatch(app).items()}
    faster = [g for g in ("Close rivals", "Midfield", "Top four") if bars["Haas"] < bars[g]]
    assert faster, "at round 1 Haas's stops should beat at least one group's"
    for g in faster:
        tile = _tile(app, f"vs {g.lower()}")
        assert tile.delta == "Haas faster" and tile.value.startswith("-"), (g, tile.value, tile.delta)


def test_only_haas_is_filled_haas_red(engine):
    colors = {name: c for name, (_, _, c) in _stopwatch(open_screen("pit-lane")).items()}
    assert str(colors.pop("Haas")).lower() == ACCENT
    assert all(str(c).lower() != ACCENT for c in colors.values()), colors


def test_ac13_and_ac14_screen_5_table_gives_the_counts(engine):
    table = _table(open_screen("pit-lane"), "Stops per classified car").set_index("Group")
    gap = table["Pit-lane time per race gap"]
    assert "over 11 races" in gap["Close rivals"] and "spends more" in gap["Close rivals"]
    assert "over 11 races" in gap["Midfield"] and "spends less" in gap["Midfield"]
    assert "spends more" in gap["Top four"]
    stops = table["Stops per classified car"]
    for group, (n, of) in {"Haas": (32, 20), "Close rivals": (99, 64),
                           "Midfield": (180, 109), "Top four": (144, 82)}.items():
        assert f"{n} stops in {of} classified starts" in stops[group], (group, stops[group])
