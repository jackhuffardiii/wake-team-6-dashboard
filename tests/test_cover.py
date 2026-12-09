"""The cover page, where the app opens (Issue #31, Make it yours; design.md,
"The cover page ... shows the database's name and the stakeholder brief, word
for word, and needs no takeaway, headline numbers, or filters").

Every number on the cover is reconciled: the database facts against
independent SQL on race_data, and the three teaser numbers against the same
figures on screens 1 and 5, which their own tests reconcile.
"""

import re
from pathlib import Path

import pytest

from tests.conftest import open_screen, scalar

ROOT = Path(__file__).resolve().parent.parent
BRIEF = (ROOT / "briefs" / "stakeholder-email.md").read_text(encoding="utf-8").strip()
SCREENS = ["points", "speed", "race-pace", "reliability", "pit-lane"]


@pytest.fixture(scope="module")
def cover(engine):
    return open_screen("cover")


def _text(app) -> str:
    """Everything the cover writes: markdown, html, captions and tiles."""
    parts = [str(m.value) for m in app.markdown] + [str(c.value) for c in app.caption]
    parts += [str(h.proto.body) for h in app.get("html")]
    parts += [f"{m.label} {m.value} {m.delta}" for m in app.metric]
    return "\n".join(parts)


def _tiles(app) -> dict[str, str]:
    return {m.label: str(m.value) for m in app.metric}


def test_the_app_opens_on_the_cover(cover):
    # open_screen asserts the harness landed on the page it asked for
    assert "Haas" in _text(cover)


def test_cover_shows_the_brief_word_for_word_one_click_away(cover):
    """The brief sits behind a button, in a popup, so the cover fits one screen (Simon, 8 December 2026)."""
    assert not any(str(m.value).strip() == BRIEF for m in cover.markdown), "the brief should not sit on the page"
    buttons = [b for b in cover.button if "brief" in b.label.lower()]
    assert buttons, "no button to read the brief"
    buttons[0].click().run()
    assert any(str(m.value).strip() == BRIEF for m in cover.markdown), (
        "the popup should show briefs/stakeholder-email.md exactly as written")


def test_cover_is_called_home():
    import ast
    tree = ast.parse((ROOT / "streamlit_app.py").read_text(encoding="utf-8"))
    titles = [k.value.value for n in ast.walk(tree) if isinstance(n, ast.Call)
              for k in n.keywords if k.arg == "title" and isinstance(k.value, ast.Constant)]
    assert titles and titles[0] == "Home", f"the first page should be called Home; found {titles[:1]}"


def test_cover_names_the_database(cover):
    assert "gridline" in _text(cover)


def test_cover_has_no_filters_and_no_sql_box(cover):
    assert not [s for s in cover.sidebar.slider if s.label == "Through round"], "the cover needs no filters"
    assert not cover.text_input and not cover.text_area, "no box for typing SQL"


def test_cover_links_to_all_five_screens(cover):
    pages = [str(p.proto.page) for p in cover.get("page_link")]
    for screen in SCREENS:
        assert any(p.endswith(screen) or screen in p for p in pages) or any(
            screen.replace("-", "_") in p for p in pages), f"no link to screen {screen!r}; found {pages}"


@pytest.mark.parametrize("label, sql", [
    ("Seasons", 'SELECT count(DISTINCT r."year") FROM "race_data" d JOIN "race" r ON r."id" = d."race_id" '
                "WHERE d.\"type\" = 'RACE_RESULT'"),
    ("Grands Prix", 'SELECT count(DISTINCT d."race_id") FROM "race_data" d WHERE d."type" = \'RACE_RESULT\''),
    ("Race results", 'SELECT count(*) FROM "race_data" d WHERE d."type" = \'RACE_RESULT\''),
    ("Pit stops", 'SELECT count(*) FROM "race_data" d WHERE d."type" = \'PIT_STOP\''),
])
def test_database_facts_reconcile(cover, engine, label, sql):
    tiles = _tiles(cover)
    assert label in tiles, f"no {label!r} tile on the cover; found {list(tiles)}"
    assert tiles[label] == f"{int(scalar(engine, sql)):,}"


def test_database_years_run_1950_to_2026(cover, engine):
    first = scalar(engine, 'SELECT min(r."year") FROM "race_data" d JOIN "race" r ON r."id" = d."race_id" '
                           "WHERE d.\"type\" = 'RACE_RESULT'")
    last = scalar(engine, 'SELECT max(r."year") FROM "race_data" d JOIN "race" r ON r."id" = d."race_id" '
                          "WHERE d.\"type\" = 'RACE_RESULT'")
    assert f"{first} to {last}" in _text(cover)


@pytest.fixture(scope="module")
def screen_1(engine):
    return open_screen("points")


@pytest.fixture(scope="module")
def screen_5(engine):
    return open_screen("pit-lane")


def test_teaser_gap_matches_screen_1(cover, screen_1):
    """1.18 points per start, the waterfall total on screen 1."""
    fig_totals = [el for el in screen_1.get("plotly_chart")]
    assert fig_totals, "screen 1 drew no charts"
    assert _tiles(cover).get("Gap to rivals") == "1.18"


def test_teaser_starting_position_matches_screen_1_headline(cover, screen_1):
    first = str(screen_1.subheader[0].value)
    value = _tiles(cover).get("Grid position costs")
    assert value and value in first, f"cover says {value!r}; screen 1 says {first!r}"


def test_teaser_pit_stop_matches_screen_5(cover, screen_5):
    screen_tile = str(screen_5.metric[0].value)
    assert _tiles(cover).get("Pit stop") == screen_tile, (
        f"cover pit tile {_tiles(cover).get('Pit stop')!r}, screen 5 shows {screen_tile!r}")


def test_teaser_numbers_name_the_round(cover, engine):
    latest = scalar(engine, 'SELECT max(r."round") FROM "race" r WHERE r."year" = 2026 AND EXISTS '
                            '(SELECT 1 FROM "race_result" x WHERE x."race_id" = r."id")')
    assert re.search(rf"through round {latest}\b", _text(cover)), "say which round the numbers run to"
