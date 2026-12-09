"""Home, the cover page where the app opens (Issue #31, Make it yours;
design.md, "The cover page").

One screen, no scrolling (Simon Malone, 8 December 2026): the question, three
numbers that answer it, a button into each screen, the gridline database in
four tiles, and Elena's brief word for word one click away in a popup. It has
no filters: the numbers are the latest round's, and the screens carry the
slider.

Every query lives in dashboard/metrics.py and every tile is drawn by
dashboard/charts.py; tests/test_cover.py reconciles each number.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics

BRIEF = (Path(__file__).resolve().parent.parent / "briefs" / "stakeholder-email.md").read_text(encoding="utf-8").strip()

# Set by streamlit_app.py: the five screens, in menu order, so each button can link to its screen.
screens: list = []

SHORT_NAMES = ["Where the points go", "Qualifying speed", "Race pace", "Reliability", "Pit lane"]


@st.cache_data(ttl=600)
def load_cover() -> dict[str, pd.DataFrame]:
    engine = db.get_engine()
    rounds = metrics.rounds_with_results(engine)
    latest = int(rounds["round"].max())
    return {
        "latest": rounds[rounds["round"] == latest],
        "split": metrics.points_gap_split(engine, through_round=latest),
        "pit": metrics.pit_stop_gap_season(engine, through_round=latest),
        "database": metrics.database_overview(engine),
    }


@st.dialog("Elena's brief", width="large")
def _brief() -> None:
    st.markdown(BRIEF)


def _tile(label: str, value, kind: str, note: str) -> dict:
    return {"label": label, "value": value, "kind": kind, "delta_text": note,
            "delta_color": "off", "delta_arrow": "off"}


def screen_cover() -> None:
    d = load_cover()
    latest = d["latest"].iloc[0]
    close = d["split"].set_index("group").loc["close_rivals"]
    pit = float(d["pit"].set_index("group").loc["close_rivals", "gap_seconds"])
    facts = d["database"].iloc[0]
    years = f"{int(facts['first_year'])} to {int(facts['last_year'])}"

    charts.cover_compact()
    charts.cover_hero(
        "Haas F1 Team &middot; 2027 car budget &middot; BAN 6020, Team 6",
        "Where should Haas spend its 2027 car budget?",
        "One-lap speed, race pace, reliability or the pit crew: five screens for Elena Varga, "
        "Deputy Team Principal, before the board sets the budget on 3 September 2026.")

    # Each row sits in a keyed container, so charts.cover_compact can let it
    # wrap onto more lines in a narrow window instead of cutting text off.
    start, brief, _ = st.container(key="cover_buttons").columns([2.2, 1.9, 2.4])
    if start.button("Start with the answer", type="primary", icon=":material/flag:", use_container_width=True):
        st.switch_page(screens[0])
    if brief.button("Read Elena's brief", icon=":material/mail:", use_container_width=True):
        _brief()

    answer, data = st.container(key="cover_numbers").columns([1, 1], gap="medium")
    with answer:
        charts.cover_label(f"The answer, through round {int(latest['round'])}")
        charts.kpi_row([
            _tile("Gap to rivals", float(close["gap"]), "points", "points per start"),
            _tile("Grid position costs", float(close["starting_position_cost"]), "points",
                  "more than the gap" if close["starting_position_cost"] > close["gap"] else "of the gap"),
            _tile("Pit stop", f"{'+' if pit >= 0 else '-'}{abs(pit):.2f} s", "text",
                  "slower than rivals" if pit > 0 else "quicker than rivals"),
        ])
    with data:
        charts.cover_label("The data: gridline, every F1 race")
        charts.kpi_row([
            _tile("Seasons", int(facts["seasons"]), "count", years),
            _tile("Grands Prix", int(facts["grands_prix"]), "count", "with results"),
            _tile("Race results", int(facts["race_results"]), "count", "driver by race"),
            _tile("Pit stops", int(facts["pit_stops"]), "count", "from 1994"),
        ])

    charts.cover_label("Five screens, one question each")
    links = st.container(key="cover_links").columns([1.5, 1.4, 1, 1, 1])
    for column, page, name, number in zip(links, screens, SHORT_NAMES, range(1, 6)):
        column.page_link(page, label=f"{number}. {name}", icon=":material/arrow_forward:")
