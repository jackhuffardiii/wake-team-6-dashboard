"""Screen 1, "Where the points go": how Haas compares with the close rivals,
the midfield and the top four (design.md, screen 1; spec AC-1 to AC-6, AC-22,
AC-24, AC-25).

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
              "race_pace_cost": "Race pace and everything else",
              "finishing_cost": "Finishing"}


# One cached loader for the whole screen: every figure comes from the server
# once per ten minutes, however many people open the page.
@st.cache_data(ttl=600)
def load_screen_1() -> dict[str, pd.DataFrame]:
    engine = db.get_engine()
    return {
        "per_start": metrics.points_per_start(engine),
        "split": metrics.points_gap_split(engine),
        "split_2025": metrics.points_gap_split(engine, first_year=2025),
        "split_2022": metrics.points_gap_split(engine, first_year=2022),
        "tie_out": metrics.standings_tie_out(engine),
        "groups": metrics.comparison_groups(engine),
        "names": metrics.constructor_names(engine),
        "front_gap": metrics.front_to_close_rivals_gap(engine),
        "qualifying": metrics.average_qualifying_position(engine),
        "q1_gap": metrics.q1_gap_to_fastest(engine),
        "finishing": metrics.average_finishing_position(engine),
        "places": metrics.average_places_gained(engine),
        "finish_rate": metrics.finishing_rate(engine),
        "lap_gap": metrics.fastest_lap_gap(engine),
    }


def _ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _two_places(x: float) -> str:
    return f"{round(float(x), 2) + 0.0:.2f}"  # "+ 0.0" turns -0.00 into 0.00


def _by_group(df: pd.DataFrame, column: str) -> dict[str, float]:
    return {GROUP_NAMES[g]: float(v) for g, v in zip(df["group"], df[column])}


def _split_chart(row: pd.Series) -> None:
    parts = pd.DataFrame({"part": list(PART_NAMES.values()),
                          "cost": [float(row[c]) for c in PART_NAMES]})
    charts.show(charts.split_bar(parts, "part", "cost"))


def screen_points() -> None:
    d = load_screen_1()
    per_start = d["per_start"].set_index("group")["points_per_start"]
    split = d["split"].set_index("group")
    close, mid, top = split.loc["close_rivals"], split.loc["midfield"], split.loc["top_four"]
    q1 = d["q1_gap"].set_index("group")["gap_seconds"]
    lap = d["lap_gap"].set_index("group")

    names = dict(zip(d["names"]["constructor_id"], d["names"]["name"]))
    groups = d["groups"].set_index("constructor_id")
    standings = d["tie_out"].set_index("constructor_id")["standings_points"]
    haas_position = int(groups.loc["haas", "position_number"])
    sixth_id = groups.index[groups["position_number"] == 6][0]
    close_names = ", ".join(names[c] for c in groups.index[groups["group"] == "close_rivals"])
    group_note = (f"Close rivals: positions 5 to 8 except Haas ({close_names}). Midfield: every "
                  "team outside the top four except Haas. 2026 season so far.")

    st.title("Where the points go")

    # Headline and the four tiles
    cost, gap = float(close["starting_position_cost"]), float(close["gap"])
    takeaway = f"Starting position costs Haas {_two_places(cost)} points per start against its close rivals"
    takeaway += f", more than the whole {_two_places(gap)} gap" if cost > gap else f" of a {_two_places(gap)} gap"
    takeaway += "; race pace is ahead." if close["race_pace_cost"] < 0 else "."
    charts.headline(takeaway, "Grand Prix points per start, Haas against the close rivals. " + group_note)
    charts.kpi_row([
        {"label": "Points per start", "value": per_start["haas"], "kind": "points",
         "delta": per_start["haas"] - per_start["close_rivals"], "versus": "vs close rivals"},
        {"label": "Starting position cost", "value": cost, "kind": "points",
         "delta_text": "largest part", "delta_color": "inverse"},
        {"label": "Q1 gap to fastest", "value": q1["haas"], "kind": "seconds",
         "delta": q1["haas"] - q1["close_rivals"], "versus": "vs close rivals", "delta_color": "inverse"},
        {"label": f"Standings, {_ordinal(haas_position)}", "value": standings["haas"], "kind": "count",
         "delta": standings[sixth_id] - standings["haas"],
         "versus": f"pts behind 6th ({names[sixth_id]})", "delta_color": "inverse"},
    ])

    # The gap and its three parts, against the close rivals and the midfield
    parts = {PART_NAMES[c]: float(close[c]) for c in PART_NAMES}
    biggest = max(parts, key=parts.get)
    charts.headline(
        f"{biggest} is the gap to fix first",
        "Grand Prix points per start, split into parts; a negative part is where Haas is ahead. " + group_note,
    )
    left, right = st.columns(2)
    with left:
        st.markdown(f"**Against the close rivals: gap {_two_places(gap)}**")
        _split_chart(close)
    with right:
        st.markdown(f"**Against the midfield: gap {_two_places(mid['gap'])}**")
        _split_chart(mid)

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
        f"{_ordinal(int(now['rank']))} widest gap of {len(front)} seasons since {int(front['year'].min())}"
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

    # One-lap speed and race pace
    charts.headline(
        f"Haas is {_two_places(q1['haas'] - q1['close_rivals'])} s off its close rivals over a lap, "
        f"{_two_places(lap.loc['haas', 'gap_seconds'] - lap.loc['close_rivals', 'gap_seconds'])} s in a race",
        "Mean gap to the fastest Q1 lap and to the fastest race lap in each race, in seconds. " + group_note,
    )
    left, right = st.columns(2)
    with left:
        st.markdown("**Q1 gap to fastest**")
        q1_df = pd.DataFrame({"group": [GROUP_NAMES[g] for g in q1.index], "gap": q1.values})
        charts.show(charts.ranked_bar(q1_df, "group", "gap", kind="seconds", highlight="Haas"))
    with right:
        st.markdown("**Fastest race lap gap**")
        labels = {g: f"{GROUP_NAMES[g]} ({n} laps)" for g, n in zip(lap.index, lap["laps"])}
        lap_df = pd.DataFrame({"group": list(labels.values()), "gap": lap["gap_seconds"].values})
        charts.show(charts.ranked_bar(lap_df, "group", "gap", kind="seconds", highlight=labels["haas"]))
    st.caption("The race lap gap uses one lap per driver per race, so tyres and traffic add noise.")

    rate = d["finish_rate"].set_index("group")
    st.dataframe(pd.DataFrame({
        "Group": [GROUP_NAMES[g] for g in d["qualifying"]["group"]],
        "Average qualifying position": [_two_places(v) for v in d["qualifying"]["average_position"]],
        "Average finishing position": [_two_places(v) for v in d["finishing"]["average_position"]],
        "Places gained": [_two_places(v) for v in d["places"]["average_places_gained"]],
        "Finishing rate": [f"{rate.loc[g, 'finishing_rate']:.1%} ({rate.loc[g, 'classified']} of {rate.loc[g, 'starts']})"
                           for g in d["qualifying"]["group"]],
    }), hide_index=True)
