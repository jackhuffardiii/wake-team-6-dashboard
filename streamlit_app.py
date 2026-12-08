"""The dashboard's four screens. Run it with:  streamlit run streamlit_app.py

The page menu lists the screens in the order design.md draws them. Every
query lives in dashboard/metrics.py and every chart is drawn by
dashboard/charts.py; each screen is a function in views/.

Rule for a public app on a shared login: no box where a viewer can type SQL.
Filters (dropdowns, sliders, dates) pass values to the queries as parameters.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics
from views import placeholders, screen_climbed, screen_points, screen_reliability

st.set_page_config(page_title="Haas 2027 budget", layout="wide")


@st.cache_data(ttl=600)
def load_rounds() -> pd.DataFrame:
    return metrics.rounds_with_results(db.get_engine())


pages = [
    st.Page(screen_points.screen_points, title="1. Where the points go", url_path="points", default=True),
    st.Page(screen_reliability.screen_reliability, title="2. Reliability", url_path="reliability"),
    st.Page(placeholders.screen_pit_lane, title="3. Pit lane", url_path="pit-lane"),
    st.Page(screen_climbed.screen_climbed, title="4. How teams climbed", url_path="climbed"),
]
page = st.navigation(pages)
charts.checkered_strip(st.sidebar)

# The "Through round" slider for screens 1 to 3 (spec, Filters). It lives here,
# not in each screen, so the chosen round stays put while moving between them;
# each screen reads it from st.session_state["through_round"].
if page.url_path != "climbed":
    rounds = load_rounds().set_index("round")
    latest = int(rounds.index.max())
    chosen = st.sidebar.slider(
        "Through round", 1, latest, latest, key="through_round",
        help="Every figure on this screen, and which teams sit in each group, "
             "is read from the 2026 results up to this round.")
    race = rounds.loc[chosen]
    st.sidebar.caption(f"After the {race['grand_prix']}, {pd.Timestamp(race['date']):%-d %B %Y}")

charts.checkered_strip()  # the banner at the top of every screen (design.md, Page)
page.run()
