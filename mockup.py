"""Mockup of the four screens drawn in design.md, with fixed numbers.

It never connects to the database. Group figures are the spec's round 12
values, pasted in; the race-by-race series are made up. Run with
`streamlit run mockup.py`.
"""

import pandas as pd
import streamlit as st

from dashboard import charts

st.set_page_config(page_title="Haas 2027 budget: mockup", layout="wide")

GROUPS = ["Haas", "Close rivals", "Midfield", "Top four"]
GROUP_NOTE = (
    "Close rivals: positions 5 to 8 except Haas (Racing Bulls, Alpine, Audi). "
    "Midfield: every team outside the top four except Haas. 2026, rounds 1 to 12."
)

SCREENS = ["1. Where the points go", "2. Reliability", "3. Pit lane", "4. How teams climbed"]


def screen_points():
    charts.headline(
        "Starting position costs Haas 1.41 points per start against its close rivals, "
        "more than the whole 1.18 gap; race pace is ahead."
    )
    charts.kpi_row([
        {"label": "Points per start", "value": 0.83, "kind": "points", "delta": -1.18, "versus": "vs close rivals"},
        {"label": "Starting position cost", "value": 1.41, "kind": "points", "delta": 0.23, "versus": "over the whole gap"},
        {"label": "Q1 gap to fastest", "value": 1.25, "kind": "seconds", "delta": 0.30, "versus": "vs close rivals"},
        {"label": "Standings, 7th", "value": 21, "kind": "count", "delta": -42, "versus": "vs 6th (Alpine)"},
    ])

    charts.headline(
        "Starting position is the gap to fix first",
        "Grand Prix points per start, split into parts; a negative part is where Haas is ahead. " + GROUP_NOTE,
    )
    left, right = st.columns(2)
    with left:
        st.markdown("**Against the close rivals: gap 1.18**")
        charts.show(charts.split_bar(pd.DataFrame({
            "part": ["Starting position", "Race pace and everything else", "Finishing"],
            "cost": [1.41, -0.32, 0.09]}), "part", "cost"))
    with right:
        st.markdown("**Against the midfield: gap 0.26**")
        charts.show(charts.split_bar(pd.DataFrame({
            "part": ["Starting position", "Race pace and everything else", "Finishing"],
            "cost": [0.51, -0.20, -0.05]}), "part", "cost"))
    st.caption(
        "On grid-slot curves built from 2025 and 2026, and from 2022 to 2026, the starting position "
        "cost against the close rivals is 0.98 and 1.09, and race pace and everything else is 0.11 and 0.00."
    )
    st.caption("Top four, for reference: gap 10.34 points per start, of which starting position 10.11.")
    st.caption("The top four score 7.30 times a team in 5th to 8th: the 4th widest gap of 21 seasons since 2006.")
    with st.expander("Standings totals after round 12 (tie-out)"):
        st.dataframe(pd.DataFrame({
            "Team": ["Mercedes", "Ferrari", "McLaren", "Red Bull", "Racing Bulls", "Alpine", "Haas",
                     "Audi", "Williams", "Aston Martin", "Cadillac"],
            "Group": ["Top four"] * 4 + ["Close rivals"] * 2 + ["Haas", "Close rivals"] + ["Midfield"] * 3,
            "Grand Prix points": [365, 290, 210, 174, 62, 61, 20, 16, 11, 3, 0],
            "Sprint points": [60, 48, 53, 12, 4, 2, 1, 0, 0, 0, 0],
            "Standings total": [425, 338, 263, 186, 66, 63, 21, 16, 11, 3, 0],
        }), hide_index=True)

    charts.headline(
        "Haas is 0.30 s off its close rivals over a lap, 0.61 s in a race",
        "Mean gap to the fastest Q1 lap and to the fastest race lap in each race, in seconds. " + GROUP_NOTE,
    )
    left, right = st.columns(2)
    with left:
        st.markdown("**Q1 gap to fastest**")
        charts.show(charts.ranked_bar(pd.DataFrame({"group": GROUPS, "gap": [1.25, 0.95, 1.54, 0.39]}),
                                      "group", "gap", kind="seconds", highlight="Haas"))
    with right:
        st.markdown("**Fastest race lap gap**")
        charts.show(charts.ranked_bar(pd.DataFrame({"group": GROUPS, "gap": [2.51, 1.90, 2.69, 0.72]}),
                                      "group", "gap", kind="seconds", highlight="Haas"))
    st.caption("The race lap gap uses one lap per driver per race, so tyres and traffic add noise.")
    st.dataframe(pd.DataFrame({
        "Group": GROUPS,
        "Average qualifying position": ["15.21", "11.81", "15.21", "4.53"],
        "Average finishing position": ["12.75", "10.22", "12.19", "4.78"],
        "Places gained": ["1.65", "1.58", "2.20", "0.16"],
        "Finishing rate": ["83.3% (20 of 24)", "92.8% (64 of 69)", "77.9% (109 of 140)", "88.2% (82 of 93)"],
    }), hide_index=True)


def screen_reliability():
    charts.headline(
        "Haas's cars broke in 12.5% of entries, more than the close rivals' 9.7%, "
        "but failures cost only 0.07 points per entry."
    )
    charts.kpi_row([
        {"label": "Mechanical failure rate", "value": 0.125, "kind": "percent", "delta": 0.028, "versus": "vs close rivals"},
        {"label": "Points lost per entry", "value": 0.07, "kind": "points", "delta": -0.12, "versus": "vs close rivals"},
        {"label": "Incident rate", "value": 0.042, "kind": "percent", "delta": 0.028, "versus": "vs close rivals"},
    ])

    charts.headline(
        "Failures cost Haas less than its rivals: 0.07 points per entry",
        "Estimate: expected Grand Prix points from the grid slot of each mechanical failure, per race entry. " + GROUP_NOTE,
    )
    charts.show(charts.ranked_bar(pd.DataFrame({"group": GROUPS, "lost": [0.07, 0.19, 0.15, 0.92]}),
                                  "group", "lost", kind="points", highlight="Haas"))

    charts.headline(
        "Haas fails more often than the close rivals and the top four",
        "Share of race entries ending in a mechanical failure; incidents are shown separately. " + GROUP_NOTE,
    )
    labels = ["Haas (3 of 24)", "Close rivals (7 of 72)", "Midfield (28 of 144)", "Top four (9 of 96)"]
    charts.show(charts.ranked_bar(pd.DataFrame({"group": labels, "rate": [0.125, 0.097, 0.194, 0.094]}),
                                  "group", "rate", kind="percent", highlight="Haas (3 of 24)"))
    st.dataframe(pd.DataFrame({
        "Group": GROUPS,
        "Incident rate": ["4.2% (1 of 24)", "1.4% (1 of 72)", "3.5% (5 of 144)", "5.2% (5 of 96)"],
    }), hide_index=True)


def screen_pit():
    charts.headline("Haas's median stop is 1.50 s slower than its close rivals', and slower than every group's.")
    charts.kpi_row([
        {"label": "Per-stop gap vs close rivals", "value": 1.50, "kind": "seconds"},
        {"label": "Per-stop gap vs midfield", "value": 1.30, "kind": "seconds"},
        {"label": "Per-stop gap vs top four", "value": 1.88, "kind": "seconds"},
        {"label": "Stops per classified car", "value": 1.60, "kind": "points", "delta": 0.05, "versus": "vs close rivals"},
    ])

    charts.headline(
        "Haas's stop averages 1.50 s slower than its close rivals'",
        "Per race, Haas's median pit-lane time minus the close rivals' median, in seconds. 2026, rounds 1 to 12.",
    )
    gaps = pd.DataFrame({"Round": range(1, 13),
                         "gap": [-0.12, 2.71, 0.62, 0.21, 4.45, 3.26, 0.33, 0.38, 1.57, 3.61, 0.71, 0.27]})
    charts.show(charts.trend_line(gaps, "Round", "gap", kind="seconds"))
    st.markdown("**Per-stop gap per race: Haas's median minus each group's median (s)**")
    st.dataframe(pd.DataFrame({
        "Round": list(range(1, 13)) + ["Season mean"],
        "vs close rivals": gaps["gap"].tolist() + [1.50],
        "vs midfield": [-1.94, 2.71, 0.49, 0.56, 5.12, 3.18, 0.28, 0.38, 1.16, 2.96, 0.36, 0.29, 1.30],
        "vs top four": [0.74, 2.61, 1.55, 1.19, 4.52, 3.43, 1.01, 0.62, 1.79, 4.48, 0.55, 0.06, 1.88],
    }).astype({"Round": str}), hide_index=True)
    st.caption("Pit-lane time includes driving through the lane, not only the stop itself.")

    charts.headline(
        "Haas stops about as often as its rivals: 1.60 stops per classified car",
        "Stops made by classified cars, divided by classified starts. " + GROUP_NOTE,
    )
    charts.show(charts.ranked_bar(pd.DataFrame({"group": GROUPS, "stops": [1.60, 1.55, 1.65, 1.76]}),
                                  "group", "stops", kind="points", highlight="Haas"))
    st.markdown("**Pit-lane time per race: Haas minus each group, per classified car (s)**")
    st.dataframe(pd.DataFrame({
        "Round": list(range(1, 12)) + ["Season mean"],
        "vs close rivals": [-13.8, 22.0, 0.1, 0.5, -6.8, -4.0, 8.2, -1.6, 7.8, 32.4, 4.9, 4.50],
        "vs midfield": [-21.2, 22.1, -6.9, -4.5, -15.7, -7.8, 2.7, -1.5, 6.4, 25.9, 0.1, -0.05],
        "vs top four": [-9.0, 15.0, -3.0, 2.0, -8.0, -5.0, 6.0, -2.0, 4.0, 20.0, -18.6, 0.13],
    }).astype({"Round": str}), hide_index=True)
    st.caption("The per-race gap swings with how many stops each team's strategy needed; "
               "the per-stop gap above is the steadier measure. Haas had no classified car in round 12.")


CLIMBS = pd.DataFrame([
    ["Red Bull 2006 to 2007", "7th to 5th", "8 to 6", "8 to 5", "6 to 9", "7 to 10", "11 to 4", "Pit stops", ""],
    ["Williams 2006 to 2007", "8th to 4th", "7 to 7", "7 to 6", "11 to 5", "8 to 3", "6 to 8", "Finishing rate", ""],
    ["Honda to Brawn 2008 to 2009", "9th to 1st", "9 to 1", "9 to 1", "7 to 1", "7 to 1", "3 to 3", "Q1 gap", ""],
    ["Red Bull 2008 to 2009", "7th to 2nd", "5 to 2", "6 to 2", "6 to 4", "3 to 3", "7 to 8", "Q1 gap", ""],
    ["Renault 2009 to 2010", "8th to 5th", "7 to 3", "8 to 5", "8 to 7", "6 to 8", "10 to 6", "Q1 gap, pit stops", ""],
    ["Williams 2013 to 2014", "9th to 3rd", "9 to 2", "9 to 3", "7 to 3", "6 to 1", "10 to 6", "Q1 gap", ""],
    ["Renault 2016 to 2018", "9th to 4th", "9 to 5", "9 to 4", "10 to 6", "5 to 4", "2 to 6", "Q1 gap, finishing rate",
     "Q1 gap (9th to 6th in 2017)"],
    ["Haas 2017 to 2018", "8th to 5th", "9 to 4", "8 to 6", "5 to 6", "6 to 4", "8 to 10", "Q1 gap", ""],
    ["McLaren 2017 to 2019", "9th to 4th", "5 to 4", "9 to 4", "10 to 8", "8 to 10", "6 to 9", "Finishing rate",
     "Finishing rate (10th to 4th in 2018)"],
    ["Racing Point 2019 to 2020", "7th to 4th", "9 to 5", "7 to 3", "4 to 8", "4 to 6", "6 to 10", "Q1 gap", ""],
    ["Aston Martin 2022 to 2023", "7th to 5th", "9 to 5", "6 to 4", "3 to 6", "2 to 7", "1 to 9", "Q1 gap", ""],
    ["Williams 2024 to 2025", "9th to 5th", "7 to 6", "9 to 5", "10 to 9", "10 to 7", "3 to 8", "Mechanical failure rate", ""],
], columns=["Climb", "Standings", "Q1 gap rank", "Average finish rank", "Finishing rate rank",
            "Mechanical failure rank", "Pit stop rank", "Changed most", "Improved first (middle year)"])


def screen_climbs(choice):
    charts.headline(
        "In 8 of 12 climbs from 7th or lower to 5th or higher, the Q1 gap improved most, "
        "Haas's own 2017 to 2018 climb included."
    )
    charts.kpi_row([
        {"label": "Climbs since 2006", "value": 12, "kind": "count"},
        {"label": "Q1 gap changed most", "value": 8, "kind": "count", "delta": 5, "versus": "vs finishing rate"},
        {"label": "Haas 2017 to 2018, Q1 rank", "value": 4, "kind": "count", "delta": 5, "versus": "places up from 9th"},
    ])

    charts.headline(
        "One-lap speed is what climbing teams improved most: 8 of 12 climbs",
        "Climbs where each cause had the largest rank improvement; ties count for each tied cause. "
        "Renamed teams are followed as one team.",
    )
    charts.show(charts.ranked_bar(pd.DataFrame({
        "cause": ["Q1 gap", "Finishing rate", "Pit stops", "Mechanical failure rate"],
        "climbs": [8, 3, 2, 1]}), "cause", "climbs", kind="count"))
    st.caption("Twelve climbs show patterns, not a formula, and 2026 brought a major rules reset.")

    charts.headline(
        "The twelve climbs, rank by rank",
        "Rank among all teams that season, 1 = best, from the last season at 7th or lower "
        "to the first at 5th or higher.",
    )
    rows = CLIMBS if choice == "All climbs" else CLIMBS[CLIMBS.Climb == choice]
    st.dataframe(rows, hide_index=True)


st.warning("Mockup: made-up numbers")
screen = st.sidebar.radio("Screen", SCREENS)
if screen == SCREENS[3]:
    climb = st.sidebar.selectbox("Climb", ["All climbs"] + CLIMBS.Climb.tolist())
else:
    st.sidebar.slider("Through round", 1, 12, 12)

st.title(screen.split(". ", 1)[1])
if screen == SCREENS[0]:
    screen_points()
elif screen == SCREENS[1]:
    screen_reliability()
elif screen == SCREENS[2]:
    screen_pit()
else:
    screen_climbs(climb)
