"""Screen 4, "Reliability": how often Haas's cars fail and why it costs little
(design.md, screen 4; spec AC-4, AC-8 to AC-10, AC-27, AC-32).

Every query lives in dashboard/metrics.py and every headline, tile and chart
is drawn by dashboard/charts.py. This file only fetches (cached for ten
minutes), shapes the numbers for the screen and writes the sentences.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics
from views.screen_points import GROUP_NAMES


@st.cache_data(ttl=600)
def load_screen_4(through_round: int) -> dict[str, pd.DataFrame]:
    engine, r = db.get_engine(), through_round
    return {
        "rates": metrics.reliability_rates(engine, through_round=r),
        "lost": metrics.points_lost_to_failures(engine, through_round=r),
        "slots": metrics.starting_position_cost(engine, through_round=r),
        "finishing": metrics.finishing_rate(engine, through_round=r),
        "by_cause": metrics.finishing_cost_by_cause(engine, through_round=r),
        "split": metrics.points_gap_split(engine, through_round=r),
    }


def _with_count(rate: float, n: int, of: int) -> str:
    """A rate with its count beside it: "4.2% (1 of 24)"."""
    return f"{charts.fmt(rate, 'percent')} ({n} of {of})"


def screen_reliability() -> None:
    through_round = st.session_state["through_round"]  # the sidebar slider, set in streamlit_app.py
    d = load_screen_4(through_round)
    rates = d["rates"].set_index("group")
    haas, close = rates.loc["haas"], rates.loc["close_rivals"]
    lost = d["lost"].set_index("group")["points_lost_per_entry"]
    finishing = d["finishing"].set_index("group")
    gap = d["split"].set_index("group").loc["close_rivals", "gap"]
    by_cause = d["by_cause"].set_index(["group", "cause"])["cost"]
    breakdowns = by_cause.get(("close_rivals", "breakdowns"), 0.0)
    # What a grid slot is worth to each group (AC-27): the mean expected
    # points from its grid slots, as in starting position cost on screen 1.
    slots = d["slots"].set_index("group")
    slot_value = {"haas": float(slots["haas_expected"].iloc[0]), **slots["group_expected"].to_dict()}

    st.title("Reliability")
    more = haas["mechanical_failure_rate"] > close["mechanical_failure_rate"]
    takeaway = (f"Haas breaks down {'more' if more else 'less'} often than its close rivals "
                f"({charts.fmt(haas['mechanical_failure_rate'], 'percent')} vs "
                f"{charts.fmt(close['mechanical_failure_rate'], 'percent')})")
    if breakdowns < 0:  # Haas lost fewer points to breakdowns than its rivals
        takeaway += f", and breakdowns gain Haas {charts.fmt(-breakdowns, 'points')} points per start on them"
    elif gap > 0:
        takeaway += (f", {'but' if more else 'and'} that costs only {charts.fmt(breakdowns, 'points')} "
                     f"of the {charts.fmt(gap, 'points')} gap")
    else:  # early rounds: Haas ahead of its close rivals on points
        takeaway += (f"; breakdowns cost {charts.fmt(breakdowns, 'points')} points per start while Haas "
                     f"leads them by {charts.fmt(-gap, 'points')}")
    charts.headline(
        takeaway,
        f"Haas against the close rivals (positions 5 to 8 except Haas), 2026 through round {through_round}.")
    charts.kpi_row([
        {"label": "Mechanical failures", "value": haas["mechanical_failure_rate"], "kind": "percent",
         "delta": haas["mechanical_failure_rate"] - close["mechanical_failure_rate"],
         "versus": "vs close rivals", "delta_color": "off"},
        {"label": "Grid slot worth", "value": slot_value["haas"], "kind": "points",
         "delta": slot_value["haas"] - slot_value["close_rivals"],
         "versus": "vs close rivals", "delta_color": "off"},
        {"label": "Breakdowns part", "value": breakdowns, "kind": "points",
         "delta_text": (f"of the {charts.fmt(gap, 'points')} gap" if gap > 0
                        else f"Haas leads by {charts.fmt(-gap, 'points')}"),
         "delta_color": "off", "delta_arrow": "off"},
    ])

    # The failure rate with counts, and beside it what a grid slot is worth (AC-27)
    labels = {r.Index: f"{GROUP_NAMES[r.Index]} ({r.mechanical_failures} of {r.entries})"
              for r in rates.itertuples()}
    failure_df = pd.DataFrame({"group": list(labels.values()), "rate": rates["mechanical_failure_rate"].values})
    slot_df = pd.DataFrame({"group": [GROUP_NAMES[g] for g in rates.index],
                            "value": [slot_value[g] for g in rates.index]})
    left, right = st.columns(2)
    with left:
        top = rates["mechanical_failure_rate"].idxmax()
        rank = int(rates["mechanical_failure_rate"].rank(ascending=False, method="min")["haas"])
        charts.headline("Haas fails most often of any group" if top == "haas" else
                        f"The {GROUP_NAMES[top].lower()} fails most often; Haas is {charts.ordinal(rank)}",
                        "Entries not classified for a reason other than an "
                        "incident, as a share of entries (starts plus non-starters).")
        charts.show(charts.ranked_bar(failure_df, "group", "rate", kind="percent", highlight=labels["haas"]))
    with right:
        lowest = min(slot_value, key=slot_value.get) == "haas"
        charts.headline(f"From Haas's grid slots a start is worth {charts.fmt(slot_value['haas'], 'points')} points"
                        + (", the lowest of any group" if lowest else ""), "Mean expected Grand Prix points from each group's "
                        "grid slots, per start.")
        charts.show(charts.ranked_bar(slot_df, "group", "value", kind="points", highlight="Haas"))
    at_close_slots = haas["mechanical_failure_rate"] * slot_value["close_rivals"]
    st.caption(
        f"At the close rivals' grid slots, Haas's {charts.fmt(haas['mechanical_failure_rate'], 'percent')} "
        f"failure rate would cost {charts.fmt(at_close_slots, 'points')} points per entry, against their "
        f"{charts.fmt(lost['close_rivals'], 'points')}: an estimate that assumes a failure is as likely "
        "from any grid slot.")

    with st.expander("Finishing, incidents and points lost"):
        charts.timing_tower(pd.DataFrame({
            "Group": [GROUP_NAMES[g] for g in rates.index],
            "Finishing rate": [_with_count(finishing.loc[g, "finishing_rate"], finishing.loc[g, "classified"],
                                           finishing.loc[g, "starts"]) for g in rates.index],
            "Incident rate": [_with_count(r.incident_rate, r.incidents, r.entries) for r in rates.itertuples()],
        }))
        least = lost.idxmin() == "haas"
        far_back = min(slot_value, key=slot_value.get) == "haas" and lost["haas"] > 0
        charts.headline(("Failures cost Haas less than any other group"
                         + (", because it starts so far back" if far_back else "")
                         if least else f"Failures cost Haas {charts.fmt(lost['haas'], 'points')} points per entry"),
                        "Points lost to failures, per entry.")
        lost_df = pd.DataFrame({"group": [GROUP_NAMES[g] for g in lost.index], "lost": lost.values})
        charts.show(charts.ranked_bar(lost_df, "group", "lost", kind="points", highlight="Haas"))
        st.caption("This is an estimate: each failure counts the points a car is expected to score "
                   "from its grid slot, on the 2026 curve. A failure with no grid slot counts as zero.")
