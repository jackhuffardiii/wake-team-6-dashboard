"""Screen 1, "Where the points go": the answer (design.md, screen 1; spec
AC-5, AC-6, AC-24, AC-25, AC-28, AC-29, AC-31).

The gap to the close rivals in four parts, the pit-lane gap as a note, and
the six turnaround climbs from 7th or 8th; the midfield, the top four and the
tie-out sit one click down. The speed and race pace detail that used to sit
here now has its own screens (#46).

Every query lives in dashboard/metrics.py and every headline, tile and chart
is drawn by dashboard/charts.py. This file only fetches (cached for ten
minutes, so every viewer shares one answer), shapes the numbers for the
screen and writes the sentences.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics

GROUP_NAMES = {"haas": "Haas", "close_rivals": "Close rivals",
               "midfield": "Midfield", "top_four": "Top four"}
PART_NAMES = {"starting_position_cost": "Starting position",
              "race_pace_cost": "Race pace and everything else"}
CAUSE_PARTS = {"breakdowns": "Breakdowns", "crashes": "Crashes", "no_reason": "No reason given"}
# Each part as the budget lever it belongs to, on screen only (the parts keep their names)
LEVER_NAMES = {"Starting position": "Qualifying speed (where Haas starts)",
               "Breakdowns": "Reliability (breakdowns)"}
MEASURE_NAMES = {"q1_gap": "Q1 gap", "finishing_rate": "Finishing rate",
                 "mechanical_rate": "Mechanical failure rate", "pit_stops": "Pit stops"}


# One cached loader for the 2026 figures: every figure comes from the server
# once per ten minutes for each round, however many people open the page.
@st.cache_data(ttl=600)
def load_screen_1(through_round: int) -> dict[str, pd.DataFrame]:
    engine, r = db.get_engine(), through_round
    return {
        "per_start": metrics.points_per_start(engine, through_round=r),
        "split": metrics.points_gap_split(engine, through_round=r),
        "by_cause": metrics.finishing_cost_by_cause(engine, through_round=r),
        "split_2025": metrics.points_gap_split(engine, first_year=2025, through_round=r),
        "split_2022": metrics.points_gap_split(engine, first_year=2022, through_round=r),
        "tie_out": metrics.standings_tie_out(engine, through_round=r),
        "groups": metrics.comparison_groups(engine, through_round=r),
        "names": metrics.constructor_names(engine, through_round=r),
        "front_gap": metrics.front_to_close_rivals_gap(engine, through_round=r),
        "pit": metrics.pit_stop_gap_season(engine, through_round=r),
    }


# The climbs are history (2006 to 2025): the slider does not change them.
@st.cache_data(ttl=600)
def load_climbs() -> dict[str, pd.DataFrame]:
    engine = db.get_engine()
    return {"climbs": metrics.climbs(engine), "changes": metrics.climb_changes(engine)}


def _two_places(x: float) -> str:
    return f"{round(float(x), 2) + 0.0:.2f}"  # "+ 0.0" turns -0.00 into 0.00


def _split_parts(row: pd.Series, causes: pd.Series) -> pd.DataFrame:
    """The gap's parts: starting position, race pace, and finishing by cause.
    A cause that costs nothing either way (no non-finish of that kind on
    either side) is left out."""
    parts = {name: float(row[col]) for col, name in PART_NAMES.items()}
    parts |= {CAUSE_PARTS[c]: float(v) for c, v in causes.items() if c != "no_reason" or abs(v) > 1e-12}
    return pd.DataFrame({"part": list(parts), "cost": list(parts.values())})


def _turnarounds(climbs: pd.DataFrame, changes: pd.DataFrame) -> pd.DataFrame:
    """The climbs from 7th or 8th to 4th or 5th, each with the cause that changed most."""
    rows = climbs[climbs["from_position"].between(7, 8) & climbs["to_position"].between(4, 5)]
    marked = changes[changes["changed_most"]]
    causes = marked.groupby(["climb", "from_year"])["measure"].apply(
        lambda m: [MEASURE_NAMES[x] for x in MEASURE_NAMES if x in set(m)])

    def cause(r):
        names = causes.get((r.climb, r.from_year), [])
        return " and ".join([names[0]] + [n.lower() for n in names[1:]]) if names else ""

    return pd.DataFrame({
        "label": [f"{r.climb} {r.from_year} to {r.to_year}" for r in rows.itertuples()],
        "team_id": rows["team_id"].values,
        "from_position": rows["from_position"].astype(int).values,
        "to_position": rows["to_position"].astype(int).values,
        "cause": [cause(r) for r in rows.itertuples()],
        "q1": ["Q1 gap" in cause(r) for r in rows.itertuples()],
        "highlight": (rows["team_id"] == "haas").values,
    })


def screen_points() -> None:
    through_round = st.session_state["through_round"]  # the sidebar slider, set in streamlit_app.py
    d = load_screen_1(through_round)
    per_start = d["per_start"].set_index("group")["points_per_start"]
    split = d["split"].set_index("group")
    close, mid, top = split.loc["close_rivals"], split.loc["midfield"], split.loc["top_four"]
    by_cause = d["by_cause"].set_index(["group", "cause"])["cost"]

    names = dict(zip(d["names"]["constructor_id"], d["names"]["name"]))
    groups = d["groups"].set_index("constructor_id")
    standings = d["tie_out"].set_index("constructor_id")["standings_points"]
    haas_position = int(groups.loc["haas", "position_number"])
    # Compare with 6th; when Haas is 6th or higher (early rounds), with the team just above.
    target = 6 if haas_position > 6 else max(haas_position - 1, 1)
    ahead_id = groups.index[groups["position_number"] == target][0]
    close_names = ", ".join(names[c] for c in groups.index[groups["group"] == "close_rivals"])
    group_note = (f"Close rivals: positions 5 to 8 except Haas ({close_names}). Midfield: every "
                  f"team outside the top four except Haas. 2026, through round {through_round}.")

    st.title("Where the points go")

    # Before round 5 the 2026 grid-slot curve has too few starts (AC-33): every figure built on it gives way to a note.
    early = through_round < metrics.CURVE_MIN_ROUNDS

    # Headline and the three tiles
    cost, gap = float(close["starting_position_cost"]), float(close["gap"])
    close_parts = _split_parts(close, by_cause.loc["close_rivals"])
    biggest = close_parts.loc[close_parts["cost"].idxmax(), "part"]
    biggest_size = close_parts.loc[close_parts["cost"].abs().idxmax(), "part"]  # largest whichever way it points
    if early:
        takeaway = (f"Haas scores {_two_places(abs(gap))} {'more' if gap < 0 else 'fewer'} points per start "
                    "than its close rivals")
    elif gap < 0:  # early rounds: Haas ahead of its close rivals
        takeaway = (f"Haas scores {_two_places(-gap)} more points per start than its close rivals; "
                    f"starting position {'costs' if cost > 0 else 'adds'} {_two_places(abs(cost))}")
    else:
        takeaway = (f"starting position {'costs' if cost >= 0 else 'gains'} Haas {_two_places(abs(cost))} "
                    "points per start against its close rivals")
        takeaway += f", more than the whole {_two_places(gap)} gap" if cost > gap else f" of a {_two_places(gap)} gap"
        # The budget call, in budget words, when where Haas starts is the biggest part
        if biggest == "Starting position":
            takeaway = "Put 2027 money into qualifying speed: " + takeaway
        else:
            takeaway = takeaway[0].upper() + takeaway[1:]
    charts.headline(takeaway, "Grand Prix points per start, Haas against the close rivals. " + group_note)
    tiles = [
        {"label": "Points per start", "value": per_start["haas"], "kind": "points",
         "delta": per_start["haas"] - per_start["close_rivals"], "versus": "vs close rivals", "delta_color": "off"},
        {"label": "Starting position cost", "value": cost, "kind": "points",
         "delta_text": "largest part" if biggest_size == "Starting position" else f"{biggest_size.lower()} is larger",
         "delta_color": "off"},
        {"label": f"Standings, {charts.ordinal(haas_position)}", "value": standings["haas"], "kind": "count",
         "delta": standings[ahead_id] - standings["haas"],
         "versus": f"behind {charts.ordinal(target)} ({names[ahead_id]})", "delta_color": "off"},  # no "pts", so it fits a narrow window
    ]
    charts.kpi_row([t for t in tiles if not (early and t["label"] == "Starting position cost")])

    # The gap to the close rivals in four parts, and the pit lane in seconds
    if early:
        charts.curve_note(through_round)
    else:
        largest = close_parts["cost"].max()
        favor = ["Race pace" if p.startswith("Race pace") else p for p in close_parts.loc[close_parts["cost"] < 0, "part"]]
        if gap >= 0 and len(favor) == 1:
            parts_takeaway = (f"{favor[0]} is the one part that runs in Haas's favor, by "
                              f"{_two_places(-close_parts['cost'].min())} points per start")
        elif gap >= 0 and favor:
            parts_takeaway = f"{' and '.join(favor)} run in Haas's favor; {biggest.lower()} costs most"
        elif gap >= 0:
            parts_takeaway = f"Every part runs against Haas; {biggest.lower()} costs most"
        elif largest > 0:  # early rounds: Haas ahead overall, but one part still costs it
            parts_takeaway = (f"Haas leads its close rivals by {_two_places(-gap)} points per start; "
                              f"{biggest.lower()} still costs it {_two_places(largest)}")
        else:
            parts_takeaway = f"Haas leads its close rivals by {_two_places(-gap)} points per start"
            if largest < 0:  # a part at exactly 0.00 is not "ahead"
                parts_takeaway += ", ahead on every part"
        charts.headline(
            parts_takeaway,
            "Grand Prix points per start. Each bar starts where the one above ended; a bar running left "
            "is where Haas is ahead, and the outlined bar is the whole gap. "
            "Finishing is split by how each non-finish ended. " + group_note,
        )
        charts.show(charts.waterfall(close_parts, "part", "cost", "Gap to the close rivals", display=LEVER_NAMES))
    pit = d["pit"].set_index("group")["gap_seconds"]
    if "close_rivals" in pit.index:
        stop = float(pit["close_rivals"])
        st.caption(f"Pit lane, in seconds since it has no points conversion: Haas's stops are "
                   f"{_two_places(abs(stop))} s {'slower' if stop > 0 else 'faster'} per stop than the close rivals'.")

    # It has been done: the six turnaround climbs
    c = load_climbs()
    turn = _turnarounds(c["climbs"], c["changes"])
    haas_in = "Haas's own climb is one of them" if turn["highlight"].any() else "Haas is not among them"
    charts.headline(
        f"{len(turn) if len(turn) != 6 else 'Six'} teams have climbed from 7th or 8th to 4th or 5th since 2006; "
        f"qualifying speed changed most in {int(turn['q1'].sum())} of the {len(turn)}",
        "Final constructor standings, 2006 to 2025: each arrow runs from the last season at 7th or 8th "
        f"to the first at 4th or 5th, labelled with the cause whose rank improved most. {haas_in}.",
    )
    charts.show(charts.climb_arrows(turn))
    st.caption("2026 brought a major rules reset, so history shows patterns, not a formula.")

    # One click down: the midfield, the top four, and the tie-out
    with st.expander("Against the midfield, the top four, and the standings tie-out"):
        if not early:
            st.markdown(f"**Against the midfield: gap {_two_places(mid['gap'])}**")
            charts.show(charts.waterfall(_split_parts(mid, by_cause.loc["midfield"]), "part", "cost",
                                         "Gap to the midfield", display=LEVER_NAMES))

            c25 = d["split_2025"].set_index("group").loc["close_rivals"]
            c22 = d["split_2022"].set_index("group").loc["close_rivals"]
            st.caption(
                "Starting position cost against the close rivals is "
                f"{_two_places(cost)} on the 2026 grid-slot curve, {_two_places(c25['starting_position_cost'])} "
                f"on the 2025-26 curve and {_two_places(c22['starting_position_cost'])} on the 2022-26 curve; "
                f"race pace and everything else is {_two_places(close['race_pace_cost'])}, "
                f"{_two_places(c25['race_pace_cost'])} and {_two_places(c22['race_pace_cost'])}."
            )
            st.caption(f"Top four, for reference: gap {_two_places(top['gap'])} points per start, "
                       f"of which starting position {_two_places(top['starting_position_cost'])}.")

        front = d["front_gap"].sort_values("rank")
        now = front[front["year"] == front["year"].max()].iloc[0]
        wider = front[front["rank"] < now["rank"]]
        behind = ", ".join(f"{int(r.year)} ({_two_places(r.gap)})" for r in wider.itertuples())
        st.caption(
            f"The top four score {_two_places(now['gap'])} times a team in 5th to 8th: the "
            f"{charts.ordinal(int(now['rank']))} widest gap of {len(front)} seasons since {int(front['year'].min())}"
            + (f", behind {behind}." if behind else ".")
        )

        st.markdown("**Standings totals (tie-out)**")
        table = d["tie_out"].assign(
            Team=lambda t: t["constructor_id"].map(names),
            Group=lambda t: t["constructor_id"].map(groups["group"]).map(GROUP_NAMES).fillna("Midfield"),
        )
        st.dataframe(pd.DataFrame({
            "Team": table["Team"], "Group": table["Group"],
            "Grand Prix points": table["grand_prix_points"].astype(int),
            "Sprint points": table["sprint_points"].astype(int),
            "Standings total": table["standings_points"].astype(int),
        }), hide_index=True)
