"""Review fixes on screen 4 (Reliability): #56 (AC-8, AC-10), #61 (AC-37), #63 part (AC-38).

Each test opens the real app on the Reliability screen and reads what is printed.
"""

import pytest

from conftest import open_screen
from test_screen_points import _table

RATES = {"Haas": "12.5% (3 of 24)", "Close rivals": "9.7% (7 of 72)",
         "Midfield": "19.4% (28 of 144)", "Top four": "9.4% (9 of 96)"}
LOST = {"Haas": "0.07", "Close rivals": "0.19", "Midfield": "0.15", "Top four": "0.92"}


@pytest.fixture(scope="module")
def screen(engine):
    return open_screen("reliability")


def _corner_headline(app) -> str:
    found = [s.value for s in app.subheader if s.value.startswith("Haas sits in the")]
    assert len(found) == 1, f"expected one corner headline, found {found}"
    return found[0]


def test_ac8_screen4_prints_every_group_rate(screen):
    table = _table(screen, "Mechanical failure rate").set_index("Group")
    assert table["Mechanical failure rate"].to_dict() == RATES


def test_ac10_screen4_prints_every_group_points_lost(screen):
    table = _table(screen, "Points lost per entry").set_index("Group")
    assert table["Points lost per entry"].to_dict() == LOST


def test_ac37_no_corner_headline_below_round_5(engine):
    # Round 1: Haas and the close rivals both lose 0.00 points per entry, a tie the corner headline used
    # to word. AC-33 now replaces points lost with a note below round 5, so the headline is gone.
    app = open_screen("reliability", rnd=1)
    assert not [s.value for s in app.subheader if s.value.startswith("Haas sits in the")]


def test_ac38_screen4_chart_heading_states_a_figure(screen):
    headline = _corner_headline(screen)
    assert "12.5%" in headline and "0.07" in headline, headline
