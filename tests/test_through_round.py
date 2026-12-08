"""Issue #27: the "Through round" slider on screens 1 to 3 (spec filters, AC-7).

The slider sits in the sidebar of screens 1 to 3, runs from round 1 to the
latest 2026 round with results and starts there. Moving it re-reads every
figure on the screen after that round, the comparison groups included.

Each test loads the real app in Streamlit's test harness and moves the slider
as a viewer would. AC-7 is checked on screen 1 for every round: the groups and
standings totals on screen equal `race_constructor_standing` after that round.
Screens 2 and 3 are checked to load at rounds 1, 6 and 12; their figures
reconcile at those rounds in test_reliability.py and test_pit_lane.py.
"""

import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from streamlit.util import calc_hash

from conftest import scalar
from dashboard.metrics import read_sql, rounds_with_results

ROOT = Path(__file__).resolve().parent.parent

RACE_AT_ROUND = """(
    SELECT r."id" FROM "race" r
    WHERE r."year" = 2026 AND r."round" <= :rnd
      AND EXISTS (SELECT 1 FROM "race_result" x WHERE x."race_id" = r."id")
    ORDER BY r."round" DESC LIMIT 1)"""


def _open(page: str | None = None) -> AppTest:
    """The app as a viewer opens it; `page` is a url_path from streamlit_app.py."""
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=180)
    if page:
        app._page_hash = calc_hash(page)
    app.run()
    assert not app.exception, [e.value for e in app.exception]
    return app


def _slider(app: AppTest):
    found = [s for s in app.sidebar.slider if s.label == "Through round"]
    assert len(found) == 1, f"expected one 'Through round' slider in the sidebar, found {len(found)}"
    return found[0]


def _move(app: AppTest, rnd: int) -> AppTest:
    _slider(app).set_value(rnd).run()
    assert not app.exception, [e.value for e in app.exception]
    return app


def _standing(engine, rnd: int):
    return read_sql(engine, f"""
        SELECT c."name", s."constructor_id", s."position_number", s."points"::float8 AS points
        FROM "race_constructor_standing" s JOIN "constructor" c ON c."id" = s."constructor_id"
        WHERE s."race_id" = {RACE_AT_ROUND}
        ORDER BY s."position_number" """, {"rnd": rnd})


@pytest.fixture(scope="module")
def screen1(engine):
    return _open()


# ---- The slider -------------------------------------------------------------

def test_rounds_with_results_reconcile_to_race_results(engine):
    """Rounds 1 to 12, each once, matching the rounds race_result has rows for."""
    independent = scalar(engine, """
        SELECT COUNT(DISTINCT r."round") FROM "race_result" rr
        JOIN "race" r ON r."id" = rr."race_id" WHERE r."year" = 2026""")
    rounds = rounds_with_results(engine)
    assert list(rounds["round"]) == list(range(1, independent + 1))
    assert independent == 12 and rounds["grand_prix"].notna().all()


def test_slider_names_the_race_it_stops_after(screen1, engine):
    last = rounds_with_results(engine).iloc[-1]
    note = [c.value for c in screen1.sidebar.caption]
    assert any(last["grand_prix"] in n for n in note), note


def test_slider_runs_from_round_1_to_the_latest_and_starts_there(screen1):
    slider = _slider(screen1)
    assert (slider.min, slider.max, slider.value) == (1, 12, 12)


def test_screen_4_has_no_round_slider(engine):
    app = _open("climbed")
    assert not [s for s in app.sidebar.slider if s.label == "Through round"]


def test_the_chosen_round_carries_over_from_screen_1_to_screens_2_and_3(engine):
    app = _move(_open(), 6)
    for page in ["reliability", "pit-lane"]:
        app._page_hash = calc_hash(page)
        app.run()
        assert _slider(app).value == 6, f"screen {page} forgot the chosen round"


# ---- AC-7: screen 1 follows the standings after every round -----------------

@pytest.mark.parametrize("rnd", range(1, 13))
def test_ac7_screen_1_groups_and_totals_equal_standings_after_each_round(screen1, engine, rnd):
    _move(screen1, rnd)
    table = next(e.value for e in screen1.dataframe if "Standings total" in e.value.columns)
    on_screen = {team: (group, int(total)) for team, group, total
                 in zip(table["Team"], table["Group"], table["Standings total"])}

    def group(row):
        if row.constructor_id == "haas":
            return "Haas"
        if row.position_number <= 4:
            return "Top four"
        return "Close rivals" if row.position_number <= 8 else "Midfield"

    expected = {row.name: (group(row), int(row.points)) for row in _standing(engine, rnd).itertuples()}
    assert on_screen == expected


@pytest.mark.parametrize("rnd", [2, 4, 12])
def test_standings_tile_compares_with_6th_or_the_team_just_above_haas(screen1, engine, rnd):
    """After round 12 Haas is 7th and is compared with 6th; after round 4 it is
    6th and is compared with 5th; after round 2 it is 4th and is compared with 3rd."""
    _move(screen1, rnd)
    st = _standing(engine, rnd).set_index("constructor_id")
    haas = st.loc["haas"]
    target = 6 if haas["position_number"] > 6 else haas["position_number"] - 1
    ahead = st[st["position_number"] == target].iloc[0]
    tile = next(m for m in screen1.metric if "standings" in m.label.lower())
    assert tile.value == f"{int(haas['points'])}"
    assert f"{int(ahead['points'] - haas['points'])}" in tile.delta
    assert ahead["name"] in tile.delta


# ---- Screens 2 and 3 load at rounds 1, 6 and 12 -----------------------------

@pytest.mark.parametrize("page", ["reliability", "pit-lane"])
def test_screens_2_and_3_have_the_slider_and_load_at_rounds_1_6_and_12(engine, page):
    app = _open(page)
    assert _slider(app).value == 12
    for rnd in (1, 6, 12):
        _move(app, rnd)


@pytest.mark.parametrize("rnd", range(1, 13))
def test_screen_1_takeaway_reads_right_when_haas_leads_or_trails(screen1, engine, rnd):
    """The opening sentence never states a negative gap: in rounds where Haas
    scores more per start than its close rivals, it says so instead."""
    _move(screen1, rnd)
    takeaway = str(screen1.subheader[0].value)
    assert not re.search(r"-\d", takeaway), takeaway
    assert ("more points per start than its close rivals" in takeaway) == ("gap" not in takeaway), takeaway
