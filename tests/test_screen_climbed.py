"""Issue #26: screen 4, "How teams climbed", in its default view (All climbs).

Each test loads the real app on screen 4 and reads what is on screen.
Acceptance tests check the values spec.md and design.md give. Reconciliation
tests check the screen against the independent rebuilds of Issues #21 and #22:
raw standings and `race_data` rows, worked out in plain Python and pandas,
never through the functions the screen calls.

What the tests expect the screen to look like (design.md, screen 4):
  * a headline saying Q1 gap changed most in 8 of 12 climbs;
  * three tiles: "Climbs found", "Q1 gap led", "Haas 2017-18 Q1 rank";
  * one count bar chart labelled "Q1 gap", "Finishing rate", "Pit stops" and
    "Mechanical failure rate";
  * one table, a row per climb, with the columns "Team", "Seasons"
    ("2006 to 2007"), "Position" ("8th to 5th"), the five measures (each
    "9 to 4"), "Changed most" (every tied cause named) and "Middle year"
    ("Q1 gap (9th to 6th in 2017)", a dash or blank for one-season climbs).
"""

import ast
import re

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from streamlit.util import calc_hash

from conftest import scalar
from test_climb_ranks import CAUSES, MEASURES, WINDOWS, _independent_best, _independent_rank
from test_climbs import _independent_climbs
from test_screen_points import (ROOT, _app_files, _bars, _block_with, _calls, _figures,
                                _is_cached_ten_minutes, _table, _tile)

LABELS = {"q1_gap": "Q1 gap", "avg_finish": "Average finishing position",
          "finishing_rate": "Finishing rate", "mechanical_rate": "Mechanical failure rate",
          "pit_stops": "Pit stops"}
CAUSE_LABELS = [LABELS[c] for c in CAUSES]
COLUMNS = {"q1_gap": "Q1 gap", "avg_finish": "Avg finish", "finishing_rate": "Finish rate",
           "mechanical_rate": "Failures", "pit_stops": "Pit stops"}


@pytest.fixture(scope="module")
def screen(engine):
    """Screen 4 as a viewer first sees it."""
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=180)
    app._page_hash = calc_hash("climbed")  # the page's url_path in streamlit_app.py
    app.run()
    assert not app.exception, [e.value for e in app.exception]
    shown = [str(t.value) for t in app.title] + [m.label for m in app.metric]
    assert "Points per start" not in shown, "this loaded screen 1, not screen 4"
    return app


def _rows(app) -> dict:
    """The climbs table, keyed by (team, from year, to year)."""
    table = _table(app, "Changed most")
    rows = {}
    for record in table.to_dict("records"):
        first, last = (int(y) for y in re.findall(r"\d{4}", str(record["Seasons"])))
        key = (record["Team"], first, last)
        assert key not in rows, f"{key} is listed twice"
        rows[key] = record
    return rows


def _numbers(cell) -> tuple:
    return tuple(int(n) for n in re.findall(r"\d+", str(cell)))


def _causes_named(cell) -> set:
    return {label for label in CAUSE_LABELS if label.lower() in str(cell).lower()}


def _independent_changed_most(engine) -> dict:
    """(team, from, to) to the cause labels that improved most."""
    marked = {}
    for climb, a, b in WINDOWS:
        change = {c: _independent_rank(engine, climb, a, a, c)
                  - _independent_rank(engine, climb, b, a, c) for c in CAUSES}
        marked[(climb, a, b)] = {LABELS[c] for c in _independent_best(change)}
    return marked


def _independent_counts(engine) -> dict:
    """Climbs where each cause changed most; a tie counts for each tied cause."""
    marked = _independent_changed_most(engine).values()
    return {label: sum(label in causes for causes in marked) for label in CAUSE_LABELS}


def _count_bar(app) -> dict:
    seen = []
    for fig in _figures(app):
        bars = _bars(fig)
        seen.append(bars)
        if set(bars) == set(CAUSE_LABELS):
            return bars
    pytest.fail(f"no bar chart on screen counts climbs by cause; charts found: {seen}")


# --- Headline and tiles -----------------------------------------------------

def test_ac18_headline_states_q1_gap_changed_most_in_8_of_12(screen):
    headlines = [str(s.value) for s in screen.subheader]
    assert any("8 of 12" in h and "q1 gap" in h.lower() for h in headlines), (
        f"no headline says the Q1 gap improved most in 8 of 12 climbs; found {headlines}")


def test_ac15_three_tiles(screen):
    found = _tile(screen, "climbs found")
    led = _tile(screen, "q1 gap led")
    haas = _tile(screen, "haas")
    assert len(screen.metric) == 3
    assert found.value == "12" and "2006" in found.delta
    assert led.value == "8 of 12"
    assert "3" in led.delta and "finishing" in led.delta.lower()
    assert "9th" in haas.value and "4th" in haas.value
    assert _numbers(haas.delta) == (8, 5)


def test_ac15_climbs_found_tile_reconciles_to_standings_rebuild(screen, engine):
    assert _tile(screen, "climbs found").value == str(len(_independent_climbs(engine)))


def test_ac18_q1_gap_led_tile_reconciles_to_race_data_rebuild(screen, engine):
    counts = _independent_counts(engine)
    tile = _tile(screen, "q1 gap led")
    assert tile.value == f"{counts['Q1 gap']} of {len(_independent_climbs(engine))}"
    assert _numbers(tile.delta) == (counts["Finishing rate"],)


def test_ac18_haas_tile_reconciles_to_race_data_and_standings(screen, engine):
    tile = _tile(screen, "haas")
    ranks = tuple(_independent_rank(engine, "Haas", year, 2017, "q1_gap") for year in (2017, 2018))
    positions = tuple(int(scalar(engine, """
        SELECT "position_number" FROM "season_constructor_standing"
        WHERE "constructor_id" = 'haas' AND "year" = :year""", {"year": year}))
        for year in (2017, 2018))
    # "Q1 rank 9th to 4th": drop the 1 of "Q1" before reading the ranks
    assert _numbers(tile.value.replace("Q1", "")) == ranks
    assert _numbers(tile.delta) == positions


# --- Count of climbs by the cause that changed most --------------------------

def test_ac18_count_bars_by_cause(screen):
    assert _count_bar(screen) == {"Q1 gap": 8, "Finishing rate": 3, "Pit stops": 2,
                                  "Mechanical failure rate": 1}


def test_ac18_count_bars_reconcile_to_race_data_rebuild(screen, engine):
    assert _count_bar(screen) == _independent_counts(engine)


def test_ac18_note_says_ties_count_for_each_tied_cause(screen):
    assert _block_with(screen, "ties count for each tied cause")


# --- The table of all twelve climbs ------------------------------------------

def test_ac15_table_lists_exactly_the_twelve_climbs(screen):
    assert set(_rows(screen)) == set(WINDOWS)
    assert len(_table(screen, "Changed most")) == 12


def test_ac15_table_positions_reconcile_to_standings_rebuild(screen, engine):
    shown = {(*key, *_numbers(row["Position"])) for key, row in _rows(screen).items()}
    assert shown == _independent_climbs(engine)


def test_ac16_williams_climb_appears_once_as_2013_to_2014(screen):
    climbs = [k for k in _rows(screen) if k[0] == "Williams" and k[2] == 2014]
    assert climbs == [("Williams", 2013, 2014)]
    assert _numbers(_rows(screen)[climbs[0]]["Position"]) == (9, 3)


def test_ac23_honda_and_brawn_appear_as_one_climb(screen):
    rows = _rows(screen)
    assert [k for k in rows if "Honda" in k[0] or "Brawn" in k[0]] == [("Honda to Brawn", 2008, 2009)]
    assert _numbers(rows[("Honda to Brawn", 2008, 2009)]["Position"]) == (9, 1)


def test_ac15_table_rank_changes_reconcile_to_race_data_rebuild(screen, engine):
    rows = _rows(screen)
    for climb, a, b in WINDOWS:
        for measure in MEASURES:
            expected = (_independent_rank(engine, climb, a, a, measure),
                        _independent_rank(engine, climb, b, a, measure))
            assert _numbers(rows[(climb, a, b)][COLUMNS[measure]]) == expected, (climb, a, measure)


def test_ac18_table_marks_the_cause_that_changed_most(screen):
    shown = {(k[0], k[1]): _causes_named(r["Changed most"]) for k, r in _rows(screen).items()}
    q1, finish, mech, pits = "Q1 gap", "Finishing rate", "Mechanical failure rate", "Pit stops"
    assert shown == {
        ("Red Bull", 2006): {pits}, ("Williams", 2006): {finish},
        ("Honda to Brawn", 2008): {q1}, ("Red Bull", 2008): {q1},
        ("Renault", 2009): {q1, pits}, ("Williams", 2013): {q1},
        ("Renault", 2016): {q1, finish}, ("Haas", 2017): {q1},
        ("McLaren", 2017): {finish}, ("Racing Point", 2019): {q1},
        ("Aston Martin", 2022): {q1}, ("Williams", 2024): {mech},
    }


def test_ac18_table_marks_reconcile_to_race_data_rebuild(screen, engine):
    shown = {key: _causes_named(row["Changed most"]) for key, row in _rows(screen).items()}
    assert shown == _independent_changed_most(engine)


def test_ac21_middle_year_column(screen):
    rows = _rows(screen)
    renault = str(rows[("Renault", 2016, 2018)]["Middle year"])
    mclaren = str(rows[("McLaren", 2017, 2019)]["Middle year"])
    assert _causes_named(renault) == {"Q1 gap"}
    assert all(part in renault for part in ("9th", "6th", "2017")), renault
    assert _causes_named(mclaren) == {"Finishing rate"}
    assert all(part in mclaren for part in ("10th", "4th", "2018")), mclaren
    for (climb, a, b), row in rows.items():
        if b - a == 1:
            assert not _causes_named(row["Middle year"]), f"{climb} {a} has no middle year"


def test_ac21_middle_year_reconciles_to_race_data_rebuild(screen, engine):
    rows = _rows(screen)
    for climb, a, b in WINDOWS:
        if b - a != 2:
            continue
        change = {c: _independent_rank(engine, climb, a, a, c)
                  - _independent_rank(engine, climb, a + 1, a, c) for c in CAUSES}
        best = _independent_best(change)
        cell = str(rows[(climb, a, b)]["Middle year"])
        assert _causes_named(cell) == {LABELS[c] for c in best}, (climb, a)
        for cause in best:
            before = _independent_rank(engine, climb, a, a, cause)
            middle = _independent_rank(engine, climb, a + 1, a, cause)
            ordinals = re.findall(r"(\d+)(?:st|nd|rd|th)", cell)
            assert [int(n) for n in ordinals] == [before, middle], cell


# --- AC-20: the note, and how the screen is built ----------------------------

def test_ac20_note_patterns_not_a_formula_and_2026_rules_reset(screen):
    assert _block_with(screen, "twelve climbs", "pattern", "formula", "2026", "major rules reset"), (
        "one note should say twelve climbs show patterns, not a formula, "
        "and that 2026 brought a major rules reset")


def test_ac15_screen_4_figures_come_from_cached_loaders():
    wanted = {"climbs", "climb_changes", "climb_improved_first"}
    cached = set()
    for path in _app_files():
        for fn in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(fn, ast.FunctionDef) and _is_cached_ten_minutes(fn):
                cached |= {c.split(".")[-1] for c in _calls(fn)}
    assert wanted <= cached, f"screen 4 has no cached loader for: {sorted(wanted - cached)}"


def test_ac21_middle_year_says_when_no_cause_improved():
    """spec.md: "if none improved, the screen says so". No climb in today's data
    is like this, so the cell is built from made-up rows."""
    from views.screen_climbed import _middle_year
    none_improved = pd.DataFrame({"measure": CAUSES, "improved_first": False})
    assert _middle_year(none_improved) == "No cause improved"
    assert _middle_year(none_improved.iloc[0:0]) == "—"  # a one-season climb has no middle year
