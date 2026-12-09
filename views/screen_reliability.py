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
    # What a grid slot is worth to each group (AC-27): the mean expected
    # points from its grid slots, as in starting position cost on screen 1.
    slots = d["slots"].set_index("group")
    slot_value = {"haas": float(slots["haas_expected"].iloc[0]), **slots["group_expected"].to_dict()}

    st.title("Reliability")
    # Before round 5 the 2026 grid-slot curve has too few starts (AC-33): points lost, and
    # everything priced from grid slots, gives way to a note.
    early = through_round < metrics.CURVE_MIN_ROUNDS
    # The headline looks ahead (#29): what Haas's failure rate would cost from the close
    # rivals' grid slots, where screen 2 says Haas should be qualifying. An estimate (AC-27).
    at_close_slots = haas["mechanical_failure_rate"] * slot_value["close_rivals"]
    would, theirs = charts.fmt(at_close_slots, "points"), charts.fmt(lost["close_rivals"], "points")
    if early:
        takeaway = (f"Haas's cars fail mechanically in {charts.fmt(haas['mechanical_failure_rate'], 'percent')} of "
                    f"entries, against the close rivals' {charts.fmt(close['mechanical_failure_rate'], 'percent')}")
    elif lost["haas"] < lost["close_rivals"] and at_close_slots > lost["close_rivals"]:
        takeaway = (f"Breakdowns cost Haas little only because it starts near the back: from its close "
                    f"rivals' grid slots they would cost {would} points per entry, more than the close rivals' {theirs}")
    else:
        takeaway = (f"From its close rivals' grid slots, Haas's breakdowns would cost {would} points per entry, "
                     f"against the close rivals' {theirs}")
    charts.headline(
        takeaway,
        (f"Share of entries (starts plus non-starters) ending in a mechanical failure, Haas against the "
         f"close rivals (positions 5 to 8 except Haas), 2026 through round {through_round}." if early else
         f"An estimate: Haas's {charts.fmt(haas['mechanical_failure_rate'], 'percent')} failure rate times "
         f"what a start from the close rivals' grid slots is worth. Haas against the close rivals "
         f"(positions 5 to 8 except Haas), 2026 through round {through_round}."))
    n, entries = int(haas["mechanical_failures"]), int(haas["entries"])
    charts.kpi_row(([
        # The close rivals' own figure in words, not a difference of two percentages (#29)
        {"label": "Mechanical failures", "value": haas["mechanical_failure_rate"], "kind": "percent",
         "delta_text": f"Close rivals {charts.fmt(close['mechanical_failure_rate'], 'percent')}",
         "delta_color": "off", "delta_arrow": "off"}]) + ([] if early else [
        {"label": "Points lost per entry", "value": lost["haas"], "kind": "points",
         "delta_text": f"Close rivals {charts.fmt(lost['close_rivals'], 'points')}",
         "delta_color": "off", "delta_arrow": "off"}]) + [
        {"label": "Haas failures", "value": f"{n} of {entries}", "kind": "text",
         "delta_text": f"One more: {charts.fmt((n + 1) / entries, 'percent')}",
         "delta_color": "off", "delta_arrow": "off"},
    ])

    # The failure rate with counts, and beside it what failures cost (AC-8, AC-10)
    labels = {r.Index: f"{GROUP_NAMES[r.Index]} ({r.mechanical_failures} of {r.entries})"
              for r in rates.itertuples()}
    slot_df = pd.DataFrame({"group": [GROUP_NAMES[g] for g in rates.index],
                            "value": [slot_value[g] for g in rates.index]})
    lowest = min(slot_value, key=slot_value.get) == "haas"

    if early:
        charts.curve_note(through_round)
        rate_df = pd.DataFrame({"group": [GROUP_NAMES[g] for g in rates.index],
                                "rate": rates["mechanical_failure_rate"].values})
        ranked = rate_df.sort_values("rate", ascending=False, ignore_index=True)
        charts.headline(f"Haas's {charts.fmt(haas['mechanical_failure_rate'], 'percent')} failure rate is "
                        f"{charts.ordinal(int(ranked.index[ranked['group'] == 'Haas'][0]) + 1)} highest of "
                        f"{len(ranked)} groups",
                        "Share of entries (starts plus non-starters) ending in a mechanical failure, by group.")
        charts.show(charts.ranked_bar(rate_df, "group", "rate", kind="percent", highlight="Haas"))
    else:
        # One quadrant chart instead of two side by side (#29): how often each group
        # breaks down across, what it costs up, crossed at the close rivals.
        rate_h, rate_c = round(haas["mechanical_failure_rate"], 3), round(close["mechanical_failure_rate"], 3)
        lost_h, lost_c = round(lost["haas"], 2), round(lost["close_rivals"], 2)  # a tie is a tie as printed
        breaks = "as often" if rate_h == rate_c else ("more" if rate_h > rate_c else "less")
        costs = "the same" if lost_h == lost_c else ("less" if lost_h < lost_c else "more")
        corner = f"Breaks down {breaks}, costs {costs}"
        # The page headline already gives the numbers; this one teaches the reader where to look.
        charts.headline(f"Haas sits in the \"{corner.lower()}\" corner, compared with its close rivals: "
                        f"{charts.fmt(haas['mechanical_failure_rate'], 'percent')} of entries, "
                        f"{charts.fmt(lost['haas'], 'points')} points lost per entry",
                        "Each dot is a group: share of entries (starts plus non-starters) ending in a mechanical "
                        "failure across, points lost to failures per entry up. Dashed lines cross at the close rivals.")
        quad = pd.DataFrame({"group": [labels[g] for g in rates.index],
                             "rate": rates["mechanical_failure_rate"].values, "lost": [lost[g] for g in rates.index]})
        charts.show(charts.quadrant(
            quad, "group", "rate", "lost", x_kind="percent", y_kind="points", highlight=labels["haas"],
            reference=labels["close_rivals"],
            x_title="Mechanical failure rate (breaks down more →)", y_title="Points lost per entry (costs more ↑)",
            corners={"top_left": "Breaks down less, costs more", "top_right": "Breaks down more, costs more",
                     "bottom_left": "Breaks down less, costs less", "bottom_right": "Breaks down more, costs less"}))
        st.caption("Points lost is an estimate: each failure counts the points a car is expected to score "
                   "from its grid slot, on the 2026 curve. A failure with no grid slot counts as zero.")

    with st.expander("Every group's failures, finishing and incidents"):
        if not early:
            charts.headline("Why: Haas starts near the back, where a start is worth "
                            f"{charts.fmt(slot_value['haas'], 'points')} points"
                            + (", the least of any group" if lowest else ""),
                            "Mean expected Grand Prix points from each group's grid slots, per start. "
                            "A car that breaks down from the back gives up few points.")
            charts.show(charts.ranked_bar(slot_df, "group", "value", kind="points", highlight="Haas"))
            st.caption(
                f"At the close rivals' grid slots, Haas's {charts.fmt(haas['mechanical_failure_rate'], 'percent')} "
                f"failure rate would cost {charts.fmt(at_close_slots, 'points')} points per entry, against their "
                f"{charts.fmt(lost['close_rivals'], 'points')}: an estimate that assumes a failure is as likely "
                "from any grid slot.")
        table = {
            "Group": [GROUP_NAMES[g] for g in rates.index],
            "Mechanical failure rate": [_with_count(r.mechanical_failure_rate, r.mechanical_failures, r.entries)
                                        for r in rates.itertuples()],
            "Points lost per entry": [charts.fmt(lost[g], "points") for g in rates.index],
            "Finishing rate": [_with_count(finishing.loc[g, "finishing_rate"], finishing.loc[g, "classified"],
                                           finishing.loc[g, "starts"]) for g in rates.index],
            "Incident rate": [_with_count(r.incident_rate, r.incidents, r.entries) for r in rates.itertuples()],
        }
        if early:
            del table["Points lost per entry"]
        charts.timing_tower(pd.DataFrame(table))
