"""The dashboard's screens. Run it with:  streamlit run streamlit_app.py

The page menu lists the screens in the order design.md draws them. Every
query lives in dashboard/metrics.py and every chart is drawn by
dashboard/charts.py; each screen is a function in views/.

Rule for a public app on a shared login: no box where a viewer can type SQL.
Filters (dropdowns, sliders, dates) pass values to the queries as parameters.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics
from views import (screen_climbed, screen_cover, screen_pit_lane, screen_points, screen_race_pace,
                   screen_reliability)

st.set_page_config(page_title="Haas 2027 budget", layout="wide")


@st.cache_data(ttl=600)
def load_rounds() -> pd.DataFrame:
    return metrics.rounds_with_results(db.get_engine())


cover = st.Page(screen_cover.screen_cover, title="Home", default=True)  # #31, served at "/"
# Streamlit serves the default page at "/" and ignores its url_path, so /cover
# is a second, hidden entry for the same cover (#64, AC-39); the menu is unchanged.
cover_address = st.Page(screen_cover.screen_cover, title="Home", url_path="cover", visibility="hidden")
pages = [
    cover,
    st.Page(screen_points.screen_points, title="1. Where the points go", url_path="points"),
    st.Page(screen_climbed.screen_speed, title="2. Qualifying speed", url_path="speed"),
    st.Page(screen_race_pace.screen_race_pace, title="3. Race pace", url_path="race-pace"),
    st.Page(screen_reliability.screen_reliability, title="4. Reliability", url_path="reliability"),
    st.Page(screen_pit_lane.screen_pit_lane, title="5. Pit lane", url_path="pit-lane"),
]
screen_cover.screens = pages[1:]  # the cover's cards link to the five screens
page = st.navigation(pages + [cover_address])
charts.livery()  # the team's look on every screen (design.md, Make it yours)
charts.checkered_strip(st.sidebar)
charts.checkered_strip()  # the banner at the top of every screen (design.md, Page)
if page.title == cover.title:  # either entry  # the cover needs no filters (design.md, "The cover page")
    page.run()
    st.stop()

# The "Through round" slider on every screen (spec, Filters). It lives here,
# not in each screen, so the chosen round stays put while moving between them;
# each screen reads it from st.session_state["through_round"].
rounds = load_rounds().set_index("round")
latest = int(rounds.index.max())
chosen = st.sidebar.slider(
    "Through round", 1, latest, latest, key="through_round",
    help="Every figure on this screen, and which teams sit in each group, "
         "is read from the 2026 results up to this round.")
race = rounds.loc[chosen]
st.sidebar.caption(f"After the {race['grand_prix']}, {pd.Timestamp(race['date']).day} {pd.Timestamp(race['date']):%B %Y}")  # %-d fails on Windows

page.run()
