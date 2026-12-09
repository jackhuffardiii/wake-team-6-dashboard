"""Screen 2, "Qualifying speed": the biggest part of the gap, and that climbing
teams fixed it first (design.md, screen 2; spec AC-1, AC-2, AC-15 to AC-21,
AC-23, AC-30, AC-32). The climbs moved here from their own screen in #46.

Every query lives in dashboard/metrics.py and every headline, tile and chart
is drawn by dashboard/charts.py.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics
from views.screen_points import GROUP_NAMES

# The five measures, in the table's column order. All but the average finishing
# position (the result itself) can be the cause that changed most.
MEASURE_NAMES = {"q1_gap": "Q1 gap", "avg_finish": "Average finishing position",
                 "finishing_rate": "Finishing rate", "mechanical_rate": "Mechanical failure rate",
                 "pit_stops": "Pit stops"}
# Short column headings, so the table fits a 1440 px screen.
COLUMN_NAMES = {"q1_gap": "Q1 gap", "avg_finish": "Avg finish", "finishing_rate": "Finish rate",
                "mechanical_rate": "Failures", "pit_stops": "Pit stops"}
# Pixel widths. Team fits the longest name ("Racing Point to Aston Martin") and is
# pinned, so it stays in view when a narrower screen scrolls the table sideways.
COLUMN_WIDTHS = {"Team": 200, "Seasons": 100, "Position": 82, "Q1 gap": 62, "Avg finish": 80,
                 "Finish rate": 84, "Failures": 68, "Pit stops": 72, "Changed most": 176,
                 "Middle year": 214}
CAUSES = [m for m in MEASURE_NAMES if m != "avg_finish"]
NUMBER_WORDS = {10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen"}
HAAS = ("haas", 2017)  # Haas's own climb: team and the season it started from


# The 2026 figures follow the "Through round" slider.
@st.cache_data(ttl=600)
def load_screen_2(through_round: int) -> dict[str, pd.DataFrame]:
    engine = db.get_engine()
    return {
        "q1": metrics.q1_gap_to_fastest(engine, through_round=through_round),
        "grid": metrics.average_qualifying_position(engine, through_round=through_round),
        # 2025 and 2026 so far: 2026 alone has too few starts per slot (spec AC-24's 2025 curve)
        "teams": metrics.team_average_qualifying_position(engine, through_round=through_round),
        "curve": metrics.expected_points_by_grid(engine, first_year=2025, through_round=through_round),
        "worth": metrics.q1_gap_worth(engine, through_round=through_round),
        "groups": metrics.comparison_groups(engine, through_round=through_round),
    }


# The climbs are history (2006 to 2025): the slider does not change them.
@st.cache_data(ttl=600)
def load_climb_detail() -> dict[str, pd.DataFrame]:
    engine = db.get_engine()
    return {
        "climbs": metrics.climbs(engine),
        "changes": metrics.climb_changes(engine),
        "first": metrics.climb_improved_first(engine),
    }


def _climb_rows(df: pd.DataFrame, team_id: str, from_year: int) -> pd.DataFrame:
    return df[(df["team_id"] == team_id) & (df["from_year"] == from_year)]


def _middle_year(first: pd.DataFrame) -> str:
    """"Q1 gap 9th → 6th, 2017", or a dash for a one-season climb."""
    if first.empty:  # one-season climbs have no middle year
        return "—"
    marked = first[first["improved_first"]]
    return " and ".join(
        f"{MEASURE_NAMES[r.measure]} {charts.ordinal(r.from_rank)} → "
        f"{charts.ordinal(r.middle_rank)}, {r.middle_year}"
        for r in marked.itertuples()) or "No cause improved"


def _table(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for climb in d["climbs"].itertuples():
        changes = _climb_rows(d["changes"], climb.team_id, climb.from_year).set_index("measure")
        row = {"Team": climb.climb,
               "Seasons": f"{climb.from_year} to {climb.to_year}",
               "Position": f"{charts.ordinal(climb.from_position)} to {charts.ordinal(climb.to_position)}"}
        for measure, name in COLUMN_NAMES.items():
            row[name] = f"{changes.loc[measure, 'from_rank']} to {changes.loc[measure, 'to_rank']}"
        row["Changed most"] = " and ".join(
            MEASURE_NAMES[m] for m in CAUSES if changes.loc[m, "changed_most"])
        row["Middle year"] = _middle_year(_climb_rows(d["first"], climb.team_id, climb.from_year))
        rows.append(row)
    return pd.DataFrame(rows)


def _shaded_cells(d: dict[str, pd.DataFrame]) -> list[tuple[int, str]]:
    """(row, column) of every cause that changed most, both when tied."""
    cells = []
    for row, climb in enumerate(d["climbs"].itertuples()):
        changes = _climb_rows(d["changes"], climb.team_id, climb.from_year)
        cells += [(row, COLUMN_NAMES[m]) for m in changes[changes["changed_most"]]["measure"]]
    return cells


ALL_CLIMBS = "All climbs"


def _climb_label(name: str, from_year: int, to_year: int) -> str:
    """"Haas 2017-18": the team, then the seasons the climb runs between."""
    return f"{name} {from_year}-{str(to_year)[-2:]}"


def _climb_filter(climbs: pd.DataFrame) -> pd.DataFrame:
    """The "Climb" dropdown (spec AC-19), one click down: every climb, or one."""
    labels = [_climb_label(c.climb, c.from_year, c.to_year) for c in climbs.itertuples()]
    choice = st.selectbox("Climb", [ALL_CLIMBS] + labels, index=0, key="climb")
    if choice == ALL_CLIMBS:
        return climbs
    return climbs[[label == choice for label in labels]].reset_index(drop=True)


def _climbs_table(d: dict[str, pd.DataFrame], total: int) -> None:
    shown = _climb_filter(d["climbs"])
    note = ("Season rank at the start and end of each climb (1 = best). Middle year: what "
            "improved first in the two-season climbs. Shaded: the cause that changed most. "
            "Dark red row: Haas.")
    if len(shown) == total:  # the expander already names the full table
        st.caption(note)
    else:
        one = shown.iloc[0]
        moved = _climb_rows(d["changes"], one["team_id"], one["from_year"]).set_index("measure")
        most = " and ".join(MEASURE_NAMES[m] for m in CAUSES if moved.loc[m, "changed_most"])
        label = _climb_label(one["climb"], one["from_year"], one["to_year"])
        charts.headline(f"{label}: {most} changed most" if most else f"{label}: no cause improved", note)
    view = {**d, "climbs": shown}
    is_haas = (shown["team_id"] == HAAS[0]) & (shown["from_year"] == HAAS[1])
    charts.highlight_table(_table(view), rows=[i for i, haas_row in enumerate(is_haas) if haas_row],
                           cells=_shaded_cells(view), widths=COLUMN_WIDTHS, pinned=("Team",))


def _grid_sections(teams: pd.DataFrame, groups: pd.DataFrame) -> list[tuple[str, int]]:
    """The grid's sections, (label, last slot), top first: the unbroken run of
    top-four teams from P1, then of close rivals and Haas, then the rest. Each
    team holds two slots in qualifying order; an empty run is left out."""
    group = dict(zip(groups["constructor_id"], groups["group"]))
    sections, run = [], 0
    for label, members in (("Top four", {"top_four"}), ("Close rivals and Haas", {"close_rivals", "haas"})):
        start = run
        while run < len(teams) and group.get(teams["constructor_id"].iloc[run]) in members:
            run += 1
        if run > start:
            sections.append((label, 2 * run))
    if run < len(teams):
        sections.append(("Back of the grid", 2 * len(teams)))
    return sections


def screen_speed() -> None:
    through_round = st.session_state["through_round"]  # the sidebar slider, set in streamlit_app.py
    s = load_screen_2(through_round)
    q1 = s["q1"].set_index("group")["gap_seconds"]
    grid = s["grid"].set_index("group")["average_position"]
    d = load_climb_detail()
    total = len(d["climbs"])

    # Climbs where each cause changed most; a tie counts for each tied cause.
    changes = d["changes"]
    counts = changes[changes["changed_most"]]["measure"].value_counts()
    counts = counts.reindex(CAUSES, fill_value=0).sort_values(ascending=False, kind="stable")
    leader = counts.index[0]
    subject = MEASURE_NAMES[leader] if leader == "q1_gap" else MEASURE_NAMES[leader].lower()

    st.title("Qualifying speed")
    worth = s["worth"].iloc[0]
    early = through_round < metrics.CURVE_MIN_ROUNDS
    takeaway = (f"Haas is {charts.fmt(abs(q1['haas'] - q1['close_rivals']), 'seconds')} a lap "
                f"{'slower than' if q1['haas'] >= q1['close_rivals'] else 'quicker than'} its close rivals in Q1")
    note = f"2026 qualifying, through round {through_round}."
    if worth["gap_seconds"] > 0:
        takeaway += f"; closing that gap is worth {charts.fmt(worth['places'], 'points')} grid places"
        note += (" Worth: the gap taken off each Haas Q1 lap, every race re-ranked with the other cars' "
                 "times unchanged")
        if early:  # the points part reads the 2026 grid-slot curve, which needs five rounds (AC-33)
            note += f", averaged over {int(worth['car_races'])} Haas cars."
        else:
            takeaway += f" and {charts.fmt(worth['points'], 'points')} points per start"
            note += (", and the old and new slots read off the 2026 grid-slot curve "
                     f"(screen 1's), averaged over {int(worth['car_races'])} Haas cars.")
    charts.headline(takeaway, note + f" Climbs from 7th or lower to 5th or higher, "
                    f"{d['climbs']['from_year'].min()} to 2025.")
    if early:
        charts.curve_note(through_round)
    charts.kpi_row([
        {"label": "Q1 gap", "value": q1["haas"], "kind": "seconds",
         "delta": q1["haas"] - q1["close_rivals"], "versus": "vs close rivals", "delta_color": "off"},
        {"label": "Average qualifying position", "value": grid["haas"], "kind": "points",
         "delta_text": f"{charts.fmt(abs(grid['haas'] - grid['close_rivals']), 'points')} places "
                       f"{'behind' if grid['haas'] >= grid['close_rivals'] else 'ahead of'} close rivals",
         "delta_color": "off", "delta_arrow": "off"},
        {"label": f"{MEASURE_NAMES[leader]} led", "value": f"{counts[leader]} of {total}",
         "kind": "text", "delta_text": f"since {d['climbs']['from_year'].min()}",
         "delta_color": "off", "delta_arrow": "off"},
    ])

    charts.headline(f"Haas lines up {charts.ordinal(round(grid['haas']))} on average, "
                    f"{charts.fmt(abs(grid['haas'] - grid['close_rivals']), 'points')} places "
                    f"{'behind' if grid['haas'] >= grid['close_rivals'] else 'ahead of'} its close rivals",
                    "")
    curve = s["curve"].set_index("grid_position")["expected_points"]
    charts.show(charts.starting_grid(s["teams"], sections=_grid_sections(s["teams"], s["groups"]),
                                     slot_points={int(k): float(v) for k, v in curve.items()}))
    st.caption("Each team takes two slots in the order of its average qualifying position, 2026 so far, "
               "in its colors; dotted lines mark where the top four's teams end, then the close rivals' "
               "and Haas's. Each slot shows the average Grand Prix points of every start from it in "
               "2025 and 2026 so far.")
    st.caption("Slot points here use 2025 and 2026 together, since one season gives too few starts per "
               "slot; screens 1 and 4 use 2026 only.")

    left, right = st.columns(2)
    with left:
        behind = [GROUP_NAMES[g].lower() for g in q1.index if g != "haas" and q1[g] > q1["haas"]]
        charts.headline(f"Haas is {charts.fmt(q1['haas'], 'seconds')} off the fastest Q1 lap, "
                        + (f"ahead {'only ' if len(behind) == 1 else ''}of the {' and the '.join(behind)}" if behind else "the slowest of any group"),
                        "Seconds behind each race's fastest Q1 time, averaged over the group's cars.")
        bars = pd.DataFrame({"group": [GROUP_NAMES[g] for g in q1.index], "gap": q1.values})
        charts.show(charts.ranked_bar(bars, "group", "gap", kind="seconds",
                                      highlight="Haas", best="Top four"))
    with right:
        charts.headline(f"The {subject} changed most in {counts[leader]} of {total} climbs", f"Climbs where each cause changed most, out of {total}.")
        bars = pd.DataFrame({"cause": [MEASURE_NAMES[m] for m in counts.index], "climbs": counts.values})
        charts.show(charts.ranked_bar(bars, "cause", "climbs", kind="count",
                                      highlight="", best=MEASURE_NAMES[leader]))
        number = NUMBER_WORDS.get(total, str(total))
        st.caption(f"Ties count for each tied cause. {number.capitalize()} climbs show patterns, not a "
                   "formula; 2026 brought a major rules reset.")

    with st.expander(f"The {NUMBER_WORDS.get(total, total)} climbs, rank by rank"):
        _climbs_table(d, total)
