"""Review findings #60 (AC-36) and #63 (AC-38) for screens 1 and 3.

What the tests expect:
  * the "Starting position cost" tile says "largest part" when starting
    position is the largest part by size (sign ignored), otherwise names the
    part that is larger (#60);
  * each chart heading on screens 1 and 3 states a figure from its chart,
    computed from the same numbers the chart draws (#63; #64 part e: "ahead
    on every part" only when every part is below zero).
"""

import re

import pytest

from conftest import open_screen
from dashboard import metrics
from test_early_rounds import _headlines
from test_screen_points import _tile

PART_NAMES = {"starting_position_cost": "Starting position", "race_pace_cost": "Race pace and everything else"}
CAUSES = {"breakdowns": "Breakdowns", "crashes": "Crashes"}


def _parts(engine, rnd) -> dict[str, float]:
    """The close-rivals gap parts, from the metrics."""
    row = metrics.points_gap_split(engine, through_round=rnd).set_index("group").loc["close_rivals"]
    by_cause = metrics.finishing_cost_by_cause(engine, through_round=rnd).set_index(["group", "cause"])["cost"]
    parts = {name: float(row[col]) for col, name in PART_NAMES.items()}
    parts |= {CAUSES[c]: float(v) for c, v in by_cause.loc["close_rivals"].items() if c in CAUSES}
    return parts


@pytest.mark.parametrize("rnd", [5, 12])  # below round 5 the tile gives way to a note (AC-33)
def test_ac36_tile_note_names_largest_by_size(engine, rnd):
    parts = _parts(engine, rnd)
    largest = max(parts, key=lambda p: abs(parts[p]))
    note = _tile(open_screen("points", rnd), "starting position cost").delta.lower()
    if largest == "Starting position":
        assert note == "largest part", (rnd, parts, note)
    else:
        assert note == f"{largest.lower()} is larger", (rnd, parts, note)
    if rnd == 12:  # starting position 1.41 against race pace -0.32, breakdowns 0.07, crashes 0.03
        assert note == "largest part"
    if rnd == 1:  # race pace is 0.00 here, so it is never the larger part
        assert "race pace" not in note, (parts, note)


@pytest.mark.parametrize("rnd", [12])  # round 1 now shows a note instead of the parts chart (AC-33)
def test_ac38_screen1_chart_heading_states_a_figure(engine, rnd):
    app = open_screen("points", rnd)
    parts = _parts(engine, rnd)
    heads = [h for h in _headlines(app) if "favor" in h or "leads its close rivals" in h
             or "Every part runs against Haas" in h]
    assert heads, _headlines(app)
    head = heads[-1]
    gap = float(metrics.points_gap_split(engine, through_round=rnd).set_index("group").loc["close_rivals", "gap"])
    figures = {f"{abs(round(v, 2)) + 0.0:.2f}" for v in [gap, *parts.values()]}
    assert any(f in head for f in figures), (rnd, head, figures)
    if rnd == 12:
        pace = -parts["Race pace and everything else"]
        assert f"{pace:.2f} points per start" in head, head
    if "ahead on every part" in head:
        assert all(v < 0 for v in parts.values()), (head, parts)


def test_ac38_screen3_chart_heading_states_a_figure(engine):
    app = open_screen("race-pace")
    lap = metrics.fastest_lap_gap(engine, through_round=12).set_index("group")["gap_seconds"]
    places = metrics.average_places_gained(engine, through_round=12).set_index("group")["average_places_gained"]
    lap_diff = round(lap["haas"], 2) - round(lap["close_rivals"], 2)
    places_diff = round(places["haas"], 2) - round(places["close_rivals"], 2)
    head = next(h for h in _headlines(app) if "over a lap" in h)
    assert f"{abs(lap_diff):.2f} s" in head, head
    assert f"{abs(places_diff):.2f} {'more' if places_diff >= 0 else 'fewer'} places a race" in head, head
    assert head.startswith("Slower" if lap_diff > 0 else "Quicker"), head
    assert re.search(r"\d", head)
