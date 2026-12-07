"""Issue #28: the climb dropdown on screen 4 (spec AC-17 and AC-19).

Each test loads the real app on screen 4, picks from the sidebar dropdown the
way a viewer would, and reads the table. Reconciliation tests check what is
shown against the rebuild from raw `race_data` rows and standings.

What the tests expect (design.md, screen 4):
  * a sidebar dropdown labelled "Climb", opening on "All climbs";
  * one other option per climb, naming the team and then the season it started
    from ("Haas 2017-18" and "Haas 2017 to 2018" both count);
  * the same climbs table as the default view, holding only the chosen climb.
"""

import re

import pytest
from streamlit.testing.v1 import AppTest
from streamlit.util import calc_hash

from test_climb_ranks import MEASURES, WINDOWS, _independent_rank
from test_screen_climbed import (COLUMNS, _causes_named, _independent_changed_most,
                                 _numbers, _rows)
from test_screen_points import ROOT, _table

ALL = "All climbs"
HAAS = ("Haas", 2017, 2018)


@pytest.fixture
def app(engine):
    """Screen 4 as a viewer first sees it."""
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=180)
    app._page_hash = calc_hash("climbed")
    app.run()
    assert not app.exception, [e.value for e in app.exception]
    return app


def _dropdown(app):
    boxes = [b for b in app.sidebar.selectbox if b.label == "Climb"]
    assert len(boxes) == 1, "screen 4 has no 'Climb' dropdown in the sidebar"
    return boxes[0]


def _choose(app, index: int):
    _dropdown(app).select_index(index).run()
    assert not app.exception, [e.value for e in app.exception]


def _choose_climb(app, climb: str, from_year: int):
    options = _dropdown(app).options
    matches = [i for i, option in enumerate(options)
               if option.startswith(f"{climb} ")
               and re.findall(r"\d{4}", option)[:1] == [str(from_year)]]
    assert len(matches) == 1, f"no single option for {climb} {from_year}; options: {options}"
    _choose(app, matches[0])


def _choose_all(app):
    _choose(app, list(_dropdown(app).options).index(ALL))


def _only_row(app, key) -> dict:
    rows = _rows(app)
    assert list(rows) == [key], f"expected only {key}; the table shows {list(rows)}"
    assert len(_table(app, "Changed most")) == 1
    return rows[key]


def test_ac19_dropdown_opens_on_all_climbs_and_offers_each_climb(app):
    box = _dropdown(app)
    assert box.options[box.index] == ALL
    assert len(box.options) == len(WINDOWS) + 1 == 13


def test_ac19_each_choice_shows_only_that_climb(app):
    for climb, a, b in WINDOWS:
        _choose_climb(app, climb, a)
        _only_row(app, (climb, a, b))


def test_ac19_all_climbs_brings_back_all_twelve(app):
    _choose_climb(app, "Haas", 2017)
    _only_row(app, HAAS)
    _choose_all(app)
    assert set(_rows(app)) == set(WINDOWS)
    assert len(_table(app, "Changed most")) == 12


def test_ac19_each_chosen_climbs_ranks_reconcile_to_race_data_rebuild(app, engine):
    changed_most = _independent_changed_most(engine)
    for climb, a, b in WINDOWS:
        _choose_climb(app, climb, a)
        row = _only_row(app, (climb, a, b))
        for measure in MEASURES:
            expected = (_independent_rank(engine, climb, a, a, measure),
                        _independent_rank(engine, climb, b, a, measure))
            assert _numbers(row[COLUMNS[measure]]) == expected, (climb, a, measure)
        assert _causes_named(row["Changed most"]) == changed_most[(climb, a, b)], (climb, a)


def test_ac17_haas_2017_18_selected_shows_its_ranks_and_q1_gap_changed_most(app):
    _choose_climb(app, "Haas", 2017)
    row = _only_row(app, HAAS)
    assert {m: _numbers(row[COLUMNS[m]]) for m in MEASURES} == {
        "q1_gap": (9, 4), "avg_finish": (8, 6), "finishing_rate": (5, 6),
        "mechanical_rate": (6, 4), "pit_stops": (8, 10),
    }
    assert _causes_named(row["Changed most"]) == {"Q1 gap"}


def test_ac17_haas_selected_ranks_reconcile_to_race_data_rebuild(app, engine):
    _choose_climb(app, "Haas", 2017)
    row = _only_row(app, HAAS)
    for measure in MEASURES:
        expected = tuple(_independent_rank(engine, "Haas", year, 2017, measure)
                         for year in (2017, 2018))
        assert _numbers(row[COLUMNS[measure]]) == expected, measure
    assert _causes_named(row["Changed most"]) == _independent_changed_most(engine)[HAAS]
