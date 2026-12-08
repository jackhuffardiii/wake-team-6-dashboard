"""The dashboard's four screens. Run it with:  streamlit run streamlit_app.py

The page menu lists the screens in the order design.md draws them. Every
query lives in dashboard/metrics.py and every chart is drawn by
dashboard/charts.py; each screen is a function in views/.

Rule for a public app on a shared login: no box where a viewer can type SQL.
Filters (dropdowns, sliders, dates) pass values to the queries as parameters.
"""

import streamlit as st

from views import placeholders, screen_climbed, screen_points, screen_reliability

st.set_page_config(page_title="Haas 2027 budget", layout="wide")

pages = [
    st.Page(screen_points.screen_points, title="1. Where the points go", url_path="points", default=True),
    st.Page(screen_reliability.screen_reliability, title="2. Reliability", url_path="reliability"),
    st.Page(placeholders.screen_pit_lane, title="3. Pit lane", url_path="pit-lane"),
    st.Page(screen_climbed.screen_climbed, title="4. How teams climbed", url_path="climbed"),
]
st.navigation(pages).run()
