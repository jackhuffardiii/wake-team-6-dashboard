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
        "stop_time": metrics.pit_stop_time_season(engine, through_round=r),
    }


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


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

    # One chart of real stop times instead of two charts of gaps (#29): the
    # difference between Haas's bar and a group's is that group's tile.
    stop_time = d["stop_time"].set_index("group")["stop_seconds"]
    slowest = stop_time.idxmax() == "haas"
    charts.headline(f"Haas's typical stop takes {charts.fmt(stop_time['haas'], 'seconds')}"
                    + (", the slowest of any group" if slowest else ""),
                    "Median pit-lane time per stop in each race, averaged over the season so far. Quickest group in purple.")
    def label(g: str) -> str:  # each group's label carries its gap to Haas, the number on its tile
        if g == "haas":
            return "Haas"
        diff = stop_time["haas"] - stop_time[g]
        return f"{GROUP_NAMES[g]} ({charts.fmt(abs(diff), 'seconds')} {'quicker' if diff > 0 else 'slower'})"

    times = pd.DataFrame({"group": [label(g) for g in stop_time.index], "seconds": stop_time.values})
    # A stopwatch strip, zoomed in on the times, so a 1.5 s gap is visible (#29)
    charts.show(charts.stopwatch(times, "group", "seconds", kind="seconds", highlight="Haas"))
    st.caption("Pit-lane time includes driving through the lane, not only the stop itself. Gaps are worked "
               "out before rounding, so one can differ by 0.01 s from the difference of the times shown.")

    with st.expander("Race by race, time per race and stops per car"):
        by_race = d["by_race"]
        close_rows = by_race[by_race["group"] == "close_rivals"]
        slower = int((close_rows["gap_seconds"] > 0).sum())
        charts.headline(f"Haas was slower than its close rivals in {slower} of {_plural(len(close_rows), 'race')}",
                        "One square per race, like sector colours on the timing screen: yellow where Haas's "
                        "median stop was slower than the group's, purple where it was faster. Hover for the seconds.")
        # Sector squares instead of a table of 36 signed numbers (#29)
        squares = by_race.assign(row=by_race["group"].map(lambda g: f"vs {GROUP_NAMES[g].lower()}"))
        charts.show(charts.sector_squares(squares, "row", "round", "gap_seconds", kind="seconds",
                                          rows=[f"vs {GROUP_NAMES[g].lower()}" for g in VERSUS]))

        races = int(time["races"].max()) if len(time) else 0
        charts.timing_tower(pd.DataFrame({
            "Group": [GROUP_NAMES[g] for g in stops.index],
            "Pit-lane time per race gap": [
                f"{_signed(time.loc[g, 'gap_seconds'])} over {_plural(int(time.loc[g, 'races']), 'race')}, Haas spends "
                f"{'more' if time.loc[g, 'gap_seconds'] > 0 else 'less'}" if g in time.index
                else "Baseline (Haas)" for g in stops.index],
            "Stops per classified car": [
                f"{charts.fmt(r.stops_per_car, 'points')} ({_plural(int(r.stops), 'stop')} in {_plural(int(r.classified_starts), 'classified start')})"
                for r in stops.itertuples()],
        }))
        st.caption("The per-race gap is Haas's total pit-lane time per classified car minus the group's; "
                   "it swings with each team's number of stops. Haas can be slower per stop yet spend less "
                   f"time in the lane per race when it stops less often. It covers "
                   f"{'the one race' if races == 1 else 'the ' + str(races) + ' races'} with a classified Haas car.")
