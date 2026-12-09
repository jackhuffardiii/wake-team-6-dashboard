"""Review fixes on screen 2 (Qualifying speed): Issues #58 (AC-34), #59 (AC-35)
and the wording of the position tile (part of #64)."""

import pytest

from conftest import open_screen
from test_screen_points import _bars, _figures, _tile

HAAS_RED = "#E6002D"
CAUSE_LABELS = {"Q1 gap", "Finishing rate", "Pit stops", "Mechanical failure rate"}


@pytest.fixture(scope="module")
def screen(engine):
    return open_screen("speed")


def test_ac34_changed_most_chart_has_no_haas_red(screen):
    """Red means Haas; the causes chart has no Haas bar, so none is red."""
    figs = [f for f in _figures(screen) if set(_bars(f)) == CAUSE_LABELS]
    assert len(figs) == 1, "the causes chart is not on screen"
    colors = [str(c).upper() for c in figs[0].data[0].marker.color]
    assert HAAS_RED not in colors


def test_ac35_grid_names_its_curve(screen):
    text = " ".join(c.value for c in screen.caption)
    assert "2025 and 2026" in text and "screens 1 and 4 use 2026 only" in text


def test_tile_says_places_behind_in_words(screen):
    tile = _tile(screen, "Average qualifying position")
    assert tile.delta.endswith(("places behind close rivals", "places ahead of close rivals")), tile.delta
    assert "+" not in tile.delta and "-" not in tile.delta
