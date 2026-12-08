"""Screen 2, "Reliability": how often Haas's cars fail and what it costs
(design.md, screen 2; spec AC-8 to AC-10).

Every query lives in dashboard/metrics.py and every headline, tile and chart
is drawn by dashboard/charts.py. This file only fetches (cached for ten
minutes), shapes the numbers for the screen and writes the sentences.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics

GROUP_NAMES = {"haas": "Haas", "close_rivals": "Close rivals",
               "midfield": "Midfield", "top_four": "Top four"}


@st.cache_data(ttl=600)
def load_screen_2() -> dict[str, pd.DataFrame]:
    engine = db.get_engine()
    return {
        "rates": metrics.reliability_rates(engine),
        "lost": metrics.points_lost_to_failures(engine),
        "slots": metrics.starting_position_cost(engine),
    }


def _with_count(rate: float, n: int, of: int) -> str:
    """A rate with its count beside it: "4.2% (1 of 24)"."""
    return f"{charts.fmt(rate, 'percent')} ({n} of {of})"


def screen_reliability() -> None:
    d = load_screen_2()
    rates = d["rates"].set_index("group")
    haas = rates.loc["haas"]

    lost = d["lost"].set_index("group")["points_lost_per_entry"]
    close = rates.loc["close_rivals"]

    st.title("Reliability")

    # Headline and the three tiles, each against the close rivals
    more = haas["mechanical_failure_rate"] > close["mechanical_failure_rate"]
    takeaway = (f"Haas's cars broke in {charts.fmt(haas['mechanical_failure_rate'], 'percent')} of entries, "
                f"{'more' if more else 'less'} than the close rivals' "
                f"{charts.fmt(close['mechanical_failure_rate'], 'percent')}")
    takeaway += (f", but failures cost only {charts.fmt(lost['haas'], 'points')} points per entry."
                 if lost["haas"] < lost["close_rivals"] else
                 f", and failures cost {charts.fmt(lost['haas'], 'points')} points per entry.")
    charts.headline(takeaway, "Haas against the close rivals (positions 5 to 8 except Haas). "
                              "2026 season so far.")
    # "inverse": more failures, points lost or incidents is bad news, so a rise shows red.
    charts.kpi_row([
        {"label": "Mechanical failures", "value": haas["mechanical_failure_rate"], "kind": "percent",
         "delta": haas["mechanical_failure_rate"] - close["mechanical_failure_rate"],
         "versus": "vs close rivals", "delta_color": "inverse"},
        {"label": "Points lost per entry", "value": lost["haas"], "kind": "points",
         "delta": lost["haas"] - lost["close_rivals"],
         "versus": "vs close rivals", "delta_color": "inverse"},
        {"label": "Incidents", "value": haas["incident_rate"], "kind": "percent",
         "delta": haas["incident_rate"] - close["incident_rate"],
         "versus": "vs close rivals", "delta_color": "inverse"},
    ])

    # Points lost to mechanical failures per entry, an estimate
    # What a grid slot is worth to each group (AC-27): the mean expected points
    # from its grid slots, as in starting position cost on screen 1.
    slots = d["slots"].set_index("group")
    slot_value = {"haas": float(slots["haas_expected"].iloc[0]), **slots["group_expected"].to_dict()}
    lost_df = pd.DataFrame({"group": [GROUP_NAMES[g] for g in lost.index], "lost": lost.values})
    slot_df = pd.DataFrame({"group": [GROUP_NAMES[g] for g in lost.index],
                            "value": [slot_value[g] for g in lost.index]})
    charts.headline(
        f"Failures cost Haas only {charts.fmt(lost['haas'], 'points')} points per entry because it starts "
        f"near the back, where a grid slot is worth {charts.fmt(slot_value['haas'], 'points')} points",
        "Estimated Grand Prix points lost to mechanical failures, and the mean expected points "
        "from each group's grid slots, per entry. 2026 season so far.",
    )
    left, right = st.columns(2)
    with left:
        st.markdown("**Points lost to failures, per entry**")
        charts.show(charts.ranked_bar(lost_df, "group", "lost", kind="points", highlight="Haas"))
    with right:
        st.markdown("**What a grid slot is worth**")
        charts.show(charts.ranked_bar(slot_df, "group", "value", kind="points", highlight="Haas"))
    at_close_slots = haas["mechanical_failure_rate"] * slot_value["close_rivals"]
    st.caption(
        "This is an estimate: each failure counts the points a car is expected to score "
        "from its grid slot, on the 2026 curve. A failure with no grid slot counts as zero. "
        f"At the close rivals' grid slots, Haas's {charts.fmt(haas['mechanical_failure_rate'], 'percent')} "
        f"failure rate would cost {charts.fmt(at_close_slots, 'points')} points per entry, against their "
        f"{charts.fmt(lost['close_rivals'], 'points')}; an estimate that assumes a failure is as likely "
        "from any grid slot."
    )

    # Mechanical failure rate, with counts, and the incident rate table
    labels = {r.Index: f"{GROUP_NAMES[r.Index]} ({r.mechanical_failures} of {r.entries})"
              for r in rates.itertuples()}
    failure_df = pd.DataFrame({"group": list(labels.values()),
                               "rate": rates["mechanical_failure_rate"].values})
    # Name every group Haas fails more often than, as the drawing's headline does.
    above = [GROUP_NAMES[g].lower() for g in rates.index
             if g != "haas" and haas["mechanical_failure_rate"] > rates.loc[g, "mechanical_failure_rate"]]
    failures = f"Haas's cars fail in {charts.fmt(haas['mechanical_failure_rate'], 'percent')} of entries"
    if above:
        failures += f", more often than the {' and '.join(above)}"
    charts.headline(
        failures,
        "Mechanical failure rate: entries not classified for a reason other than an incident, "
        "as a share of entries (starts plus non-starters). 2026 season so far.",
    )
    charts.show(charts.ranked_bar(failure_df, "group", "rate", kind="percent", highlight=labels["haas"]))
    st.dataframe(pd.DataFrame({
        "Group": [GROUP_NAMES[g] for g in rates.index],
        "Incident rate": [_with_count(r.incident_rate, r.incidents, r.entries) for r in rates.itertuples()],
    }), hide_index=True)
