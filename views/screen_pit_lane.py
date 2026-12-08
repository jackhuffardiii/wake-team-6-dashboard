"""Screen 5, "Pit lane": how much slower Haas's stops are, and whether it is
steady (design.md, screen 5; spec AC-11 to AC-14, AC-26, AC-32).

Every query lives in dashboard/metrics.py and every headline, tile and chart
is drawn by dashboard/charts.py.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics
from views.screen_points import GROUP_NAMES

VERSUS = ["close_rivals", "midfield", "top_four"]


@st.cache_data(ttl=600)
def load_screen_5(through_round: int) -> dict[str, pd.DataFrame]:
    engine, r = db.get_engine(), through_round
    return {
        "by_race": metrics.pit_stop_gap_by_race(engine, through_round=r),
        "season": metrics.pit_stop_gap_season(engine, through_round=r),
        "time": metrics.pit_time_gap_season(engine, through_round=r),
        "stops": metrics.stops_per_classified_car(engine, through_round=r),
    }


def _signed(seconds: float) -> str:
    return ("+" if seconds >= 0 else "-") + charts.fmt(abs(seconds), "seconds")


def screen_pit_lane() -> None:
    through_round = st.session_state["through_round"]  # the sidebar slider, set in streamlit_app.py
    d = load_screen_5(through_round)
    gap = d["season"].set_index("group")["gap_seconds"]
    time = d["time"].set_index("group")
    stops = d["stops"].set_index("group")

    st.title("Pit lane")
    close = f"{charts.fmt(abs(gap['close_rivals']), 'seconds')} {'behind' if gap['close_rivals'] > 0 else 'ahead of'} its close rivals"
    if (gap > 0).all():
        takeaway = f"Haas has the slowest stops of any group, {close}"
    else:
        takeaway = f"Haas's median stop is {close}"
    charts.headline(takeaway, "Median pit-lane time per stop, Haas minus each group, averaged "
                    f"over the races where both stopped. 2026 through round {through_round}.")
    charts.kpi_row([{"label": f"Per stop vs {GROUP_NAMES[g].lower()}", "value": _signed(gap[g]), "kind": "text",
                     "delta_text": "Haas slower" if gap[g] > 0 else "Haas faster",
                     "delta_color": "off", "delta_arrow": "off"}
                    for g in VERSUS])

    left, right = st.columns(2)
    with left:
        lo, hi = (charts.fmt(abs(v), "seconds") for v in (gap[VERSUS].min(), gap[VERSUS].max()))
        charts.headline(f"Haas loses {lo} to {hi} a stop to every group" if (gap[VERSUS] > 0).all()
                        else "Per-stop gap against each group", "Seconds per stop; above zero, Haas is slower.")
        bars = pd.DataFrame({"group": [GROUP_NAMES[g] for g in VERSUS], "gap": [gap[g] for g in VERSUS]})
        charts.show(charts.split_bar(bars, "group", "gap", kind="seconds", highlight=""))
    with right:
        by_race = d["by_race"][d["by_race"]["group"] == "close_rivals"]
        slower = int((by_race["gap_seconds"] > 0).sum())
        charts.headline(f"Haas was slower than its close rivals in {slower} of {len(by_race)} race{'s' if len(by_race) != 1 else ''}",
                        "Seconds per stop, one point per race.")
        charts.show(charts.trend_line(by_race, "round", "gap_seconds", kind="seconds"))
    st.caption("Pit-lane time includes driving through the lane, not only the stop itself.")

    with st.expander("Time per race and stops per car"):
        charts.timing_tower(pd.DataFrame({
            "Group": [GROUP_NAMES[g] for g in stops.index],
            "Pit-lane time per race gap": [
                f"{_signed(time.loc[g, 'gap_seconds'])} over {time.loc[g, 'races']} races, Haas losing "
                f"{'more' if time.loc[g, 'gap_seconds'] > 0 else 'less'}" if g in time.index else "—"
                for g in stops.index],
            "Stops per classified car": [
                f"{charts.fmt(r.stops_per_car, 'points')} ({r.stops} stops in {r.classified_starts} classified starts)"
                for r in stops.itertuples()],
        }))
        st.caption("The per-race gap is Haas's total pit-lane time per classified car minus the group's; "
                   "it swings with each team's number of stops.")
