"""Screen 4, "How teams climbed": what changed when a team went from 7th or
lower to 5th or higher (design.md, screen 4, default view; spec AC-15, AC-16,
AC-18, AC-20, AC-21, AC-23).

Every query lives in dashboard/metrics.py and every headline, tile and chart
is drawn by dashboard/charts.py.
"""

import pandas as pd
import streamlit as st

from dashboard import charts, db, metrics

# The five measures, in the table's column order. All but the average finishing
# position (the result itself) can be the cause that changed most.
MEASURE_NAMES = {"q1_gap": "Q1 gap", "avg_finish": "Average finishing position",
                 "finishing_rate": "Finishing rate", "mechanical_rate": "Mechanical failure rate",
                 "pit_stops": "Pit stops"}
CAUSES = [m for m in MEASURE_NAMES if m != "avg_finish"]
NUMBER_WORDS = {10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen"}
HAAS = ("haas", 2017)  # Haas's own climb: team and the season it started from


@st.cache_data(ttl=600)
def load_screen_4() -> dict[str, pd.DataFrame]:
    engine = db.get_engine()
    return {
        "climbs": metrics.climbs(engine),
        "changes": metrics.climb_changes(engine),
        "first": metrics.climb_improved_first(engine),
    }


def _climb_rows(df: pd.DataFrame, team_id: str, from_year: int) -> pd.DataFrame:
    return df[(df["team_id"] == team_id) & (df["from_year"] == from_year)]


def _middle_year(first: pd.DataFrame) -> str:
    """"Q1 gap (9th to 6th in 2017)", or a dash for a one-season climb."""
    if first.empty:  # one-season climbs have no middle year
        return "—"
    marked = first[first["improved_first"]]
    return " and ".join(
        f"{MEASURE_NAMES[r.measure]} ({charts.ordinal(r.from_rank)} to "
        f"{charts.ordinal(r.middle_rank)} in {r.middle_year})"
        for r in marked.itertuples()) or "No cause improved"


def _table(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for climb in d["climbs"].itertuples():
        changes = _climb_rows(d["changes"], climb.team_id, climb.from_year).set_index("measure")
        row = {"Team": climb.climb,
               "Seasons": f"{climb.from_year} to {climb.to_year}",
               "Position": f"{charts.ordinal(climb.from_position)} to {charts.ordinal(climb.to_position)}"}
        for measure, name in MEASURE_NAMES.items():
            row[name] = f"{changes.loc[measure, 'from_rank']} to {changes.loc[measure, 'to_rank']}"
        row["Changed most"] = " and ".join(
            MEASURE_NAMES[m] for m in CAUSES if changes.loc[m, "changed_most"])
        row["Middle year"] = _middle_year(_climb_rows(d["first"], climb.team_id, climb.from_year))
        rows.append(row)
    return pd.DataFrame(rows)


def screen_climbed() -> None:
    d = load_screen_4()
    climbs, changes = d["climbs"], d["changes"]
    total = len(climbs)

    # Climbs where each cause changed most; a tie counts for each tied cause.
    counts = changes[changes["changed_most"]]["measure"].value_counts()
    counts = counts.reindex(CAUSES, fill_value=0).sort_values(ascending=False, kind="stable")
    leader, runner_up = counts.index[0], counts.index[1]

    haas = _climb_rows(climbs, *HAAS).iloc[0]
    haas_changes = _climb_rows(changes, *HAAS).set_index("measure")
    haas_q1 = haas_changes.loc["q1_gap"]
    haas_years = f"{haas['from_year']}-{str(haas['to_year'])[-2:]}"

    st.title("How teams climbed")

    leader_name = MEASURE_NAMES[leader]
    leader_words = leader_name if leader == "q1_gap" else leader_name.lower()
    takeaway = (f"In {counts[leader]} of {total} climbs from 7th or lower to 5th or higher, "
                f"the {leader_words} improved most")
    if haas_changes.loc[leader, "changed_most"]:
        takeaway += f", Haas's own {haas_years} climb included"
    charts.headline(takeaway + ".", f"Constructor standings, {climbs['from_year'].min()} to 2025. A climb "
                    "takes at most two seasons; each cause is ranked among all teams that season.")
    charts.kpi_row([
        {"label": "Climbs found", "value": total, "kind": "count",
         "delta_text": f"since {climbs['from_year'].min()}", "delta_color": "off", "delta_arrow": "off"},
        {"label": f"{leader_name} led", "value": f"{counts[leader]} of {total}", "kind": "text",
         "delta_text": f"vs {counts[runner_up]} {MEASURE_NAMES[runner_up].lower()}", "delta_color": "off", "delta_arrow": "off"},
        {"label": f"Haas {haas_years}",
         "value": f"Q1 rank {charts.ordinal(haas_q1['from_rank'])} → {charts.ordinal(haas_q1['to_rank'])}",
         "kind": "text",
         "delta_text": (f"climb {charts.ordinal(haas['from_position'])} → "
                        f"{charts.ordinal(haas['to_position'])}"), "delta_color": "off", "delta_arrow": "off"},
    ])

    subject = "One-lap speed" if leader == "q1_gap" else leader_name
    charts.headline(f"{subject} is what climbing teams improved most",
                    f"Climbs where each cause changed most, out of {total}.")
    bars = pd.DataFrame({"cause": [MEASURE_NAMES[m] for m in counts.index], "climbs": counts.values})
    charts.show(charts.ranked_bar(bars, "cause", "climbs", kind="count", highlight=leader_name))
    number = NUMBER_WORDS.get(total, str(total))
    st.caption(f"Ties count for each tied cause. {number.capitalize()} climbs show patterns, not a "
               "formula; 2026 brought a major rules reset.")

    charts.headline(f"The {number} climbs, rank by rank",
                    "Season rank at the start and end of each climb (1 = best). Middle year: what "
                    "improved first in the two-season climbs.")
    table = _table(d)
    st.dataframe(table, hide_index=True, height=35 * (len(table) + 1) + 3)  # every row, no scrolling
