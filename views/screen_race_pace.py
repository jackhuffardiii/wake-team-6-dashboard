"""Screen 3, "Race pace": the part of the gap where Haas is ahead (design.md,
screen 3; spec AC-3, AC-22, AC-32).

Every query lives in dashboard/metrics.py and every headline, tile and chart
is drawn by dashboard/charts.py.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics
from views.screen_points import GROUP_NAMES


@st.cache_data(ttl=600)
def load_screen_3(through_round: int) -> dict[str, pd.DataFrame]:
    engine, r = db.get_engine(), through_round
    return {
        "split": metrics.points_gap_split(engine, through_round=r),
        "lap": metrics.fastest_lap_gap(engine, through_round=r),
        "finishing": metrics.average_finishing_position(engine, through_round=r),
        "places": metrics.average_places_gained(engine, through_round=r),
    }


def screen_race_pace() -> None:
    through_round = st.session_state["through_round"]  # the sidebar slider, set in streamlit_app.py
    d = load_screen_3(through_round)
    pace = d["split"].set_index("group")["race_pace_cost"].dropna()  # close rivals and midfield only
    lap = d["lap"].set_index("group")
    places = d["places"].set_index("group")["average_places_gained"]
    finishing = d["finishing"].set_index("group")["average_position"]
    close = pace["close_rivals"]

    st.title("Race pace")
    worth = charts.fmt(abs(close), "points")
    charts.headline(
        f"In the race Haas is ahead, worth {worth} points per start over its close rivals once grid "
        "slot and finishing are set aside." if close < 0 else
        f"In the race Haas is behind, worth {worth} points per start to its close rivals once grid "
        "slot and finishing are set aside.",
        f"Grand Prix points per start, 2026 through round {through_round}. Race pace and everything "
        "else is a remainder: the gap minus starting position and finishing.")
    charts.kpi_row([
        {"label": "Race pace part", "value": close, "kind": "points",
         "delta_text": "Haas ahead" if close < 0 else "Haas behind",
         "delta_color": "off", "delta_arrow": "off"},
        {"label": "Fastest race lap gap", "value": lap.loc["haas", "gap_seconds"], "kind": "seconds",
         "delta": lap.loc["haas", "gap_seconds"] - lap.loc["close_rivals", "gap_seconds"],
         "versus": "vs close rivals", "delta_color": "off"},
        {"label": "Places gained", "value": places["haas"], "kind": "points",
         "delta": places["haas"] - places["close_rivals"], "versus": "vs close rivals", "delta_color": "off"},
    ])

    charts.headline("Race pace and everything else, points per start",
                    "Below zero, Haas is ahead of the group.")
    bars = pd.DataFrame({"group": [GROUP_NAMES[g] for g in pace.index], "part": pace.values})
    charts.show(charts.split_bar(bars, "group", "part", highlight="Close rivals"))
    st.caption("A remainder: it holds whatever grid slot and finishing don't explain.")

    with st.expander("Lap gap, finishing position, places gained"):
        charts.timing_tower(pd.DataFrame({
            "Group": [GROUP_NAMES[g] for g in lap.index],
            "Fastest race lap gap": [f"{charts.fmt(r.gap_seconds, 'seconds')} ({r.laps} laps)"
                                     for r in lap.itertuples()],
            "Average finishing position": [charts.fmt(finishing[g], "points") for g in lap.index],
            "Places gained": [charts.fmt(places[g], "points") for g in lap.index],
        }))
        st.caption("The race lap gap uses one lap per driver per race, so tyres and traffic add noise.")
