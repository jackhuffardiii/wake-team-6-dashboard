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
    # Before round 5 the 2026 grid-slot curve has too few starts (AC-33): the points figures give way to a note.
    early = through_round < metrics.CURVE_MIN_ROUNDS
    # Differences of the numbers as shown (2.51 s and 1.90 s read as 0.61 s slower, not 0.60), so the
    # screen adds up for a reader with a calculator (#29). Above zero: Haas slower, gains more.
    lap_diff = round(lap.loc["haas", "gap_seconds"], 2) - round(lap.loc["close_rivals", "gap_seconds"], 2)
    places_diff = round(places["haas"], 2) - round(places["close_rivals"], 2)
    if early:
        charts.headline(
            f"Haas's fastest race laps are {charts.fmt(abs(lap_diff), 'seconds')} "
            f"{'slower' if lap_diff > 0 else 'quicker'} than its close rivals', and it gains "
            f"{charts.fmt(abs(places_diff), 'points')} {'more' if places_diff >= 0 else 'fewer'} places a race",
            f"2026 through round {through_round}. Each tile compares Haas with its close rivals.")
        charts.curve_note(through_round)
    else:
        worth = charts.fmt(abs(close), "points")
        charts.headline(
            f"Race pace {'gains' if close < 0 else 'costs'} Haas {worth} points per start "
            f"{'on' if close < 0 else 'against'} its close rivals",
            f"Grand Prix points per start, 2026 through round {through_round}. Race pace here means the "
            "points left over once starting position and finishing are accounted for. Each tile compares "
            "Haas with its close rivals.")
    charts.kpi_row(([] if early else [
        {"label": "Gained in the race" if close < 0 else "Lost in the race", "value": abs(close),
         "kind": "points", "delta_text": "points per start",
         "delta_color": "off", "delta_arrow": "off"}]) + [
        {"label": "Race lap gap", "value": lap.loc["haas", "gap_seconds"], "kind": "seconds",
         "delta_text": f"{charts.fmt(abs(lap_diff), 'seconds')} {'slower' if lap_diff > 0 else 'quicker'}",
         "delta_color": "off", "delta_arrow": "off"},
        {"label": "Places gained a race", "value": places["haas"], "kind": "points",
         "delta_text": f"{charts.fmt(abs(places_diff), 'points')} {'more' if places_diff >= 0 else 'fewer'}",
         "delta_color": "off", "delta_arrow": "off"},
    ])

    # One quadrant chart, then the sentence that reads it (#29): why a slower car still gains.
    slower, gains_more = lap_diff > 0, places_diff >= 0
    charts.headline(f"{'Slower' if slower else 'Quicker'} over a lap by {charts.fmt(abs(lap_diff), 'seconds')}, "
                    f"{'but' if slower == gains_more else 'and'} Haas makes up "
                    f"{charts.fmt(abs(places_diff), 'points')} {'more' if gains_more else 'fewer'} places a race",
                    "Each dot is a group: its race lap gap to the fastest car across, places gained a race "
                    "up. Dashed lines cross at the close rivals.")
    quad = pd.DataFrame({"group": [GROUP_NAMES[g] for g in lap.index],
                         "lap": lap["gap_seconds"].values, "places": [places[g] for g in lap.index]})
    charts.show(charts.quadrant(
        quad, "group", "lap", "places", x_kind="seconds", y_kind="points", reference="Close rivals",
        x_title="Race lap gap to the fastest car (slower →)", y_title="Places gained a race (more ↑)",
        corners={"top_left": "Quicker laps, gains more places", "top_right": "Slower laps, gains more places",
                 "bottom_left": "Quicker laps, gains fewer places",
                 "bottom_right": "Slower laps, gains fewer places"}))
    st.caption("Cars that start further back have more cars to pass, so places gained favours teams at the "
               "back of the grid, Haas included.")
    worth = [f"{charts.fmt(abs(pace[g]), 'points')} points per start {'more' if pace[g] < 0 else 'less'} "
             f"to Haas than to the {GROUP_NAMES[g].lower()}" for g in pace.index]
    st.markdown(
        f"Haas's fastest race laps are {charts.fmt(abs(lap_diff), 'seconds')} "
        f"{'slower' if slower else 'quicker'} than its close rivals', "
        f"{'yet' if slower and gains_more else 'and'} it gains {charts.fmt(places['haas'], 'points')} places "
        f"a race, {charts.fmt(abs(places_diff), 'points')} {'more' if gains_more else 'fewer'} than they do."
        + ("" if early else " Once starting position and finishing are set aside, the race is worth "
           + " and ".join(worth) + "."))

    with st.expander("Lap gap, finishing position, places gained"):
        charts.timing_tower(pd.DataFrame({
            "Group": [GROUP_NAMES[g] for g in lap.index],
            "Fastest race lap gap": [f"{charts.fmt(r.gap_seconds, 'seconds')} ({r.laps} laps)"
                                     for r in lap.itertuples()],
            "Average finishing position": [charts.fmt(finishing[g], "points") for g in lap.index],
            "Places gained": [charts.fmt(places[g], "points") for g in lap.index],
        }))
        st.caption("The race lap gap uses one lap per driver per race, so tyres and traffic add noise.")
