"""Issue #22: season ranks, what changed most and what improved first (screen 4).

The reconciliation tests read `race_data` (the app is expected to use the
session views), then work out every season measure, rank and change in plain
pandas. The acceptance tests check the values spec.md gives for AC-17, AC-18
and AC-21.
"""

from functools import lru_cache

import pandas as pd

from dashboard.metrics import climb_changes, climb_improved_first, climb_ranks, read_sql

# spec.md AC-15: (climb, last season at 7th or lower, first season at 5th or higher)
WINDOWS = [
    ("Red Bull", 2006, 2007),
    ("Williams", 2006, 2007),
    ("Honda to Brawn", 2008, 2009),
    ("Red Bull", 2008, 2009),
    ("Renault", 2009, 2010),
    ("Williams", 2013, 2014),
    ("Renault", 2016, 2018),
    ("Haas", 2017, 2018),
    ("McLaren", 2017, 2019),
    ("Racing Point", 2019, 2020),
    ("Aston Martin", 2022, 2023),
    ("Williams", 2024, 2025),
]
CONSTRUCTORS = {"Honda to Brawn": ("honda", "brawn")}
CAUSES = ["q1_gap", "finishing_rate", "mechanical_rate", "pit_stops"]
MEASURES = CAUSES + ["avg_finish"]
INCIDENTS = ["Accident", "Collision", "Collision damage", "Car damaged"]


def _constructor(climb: str, year: int, from_year: int) -> str:
    if climb in CONSTRUCTORS:
        return CONSTRUCTORS[climb][0 if year == from_year else 1]
    return climb.lower().replace(" ", "-")


@lru_cache(maxsize=1)
def _independent_season_ranks(engine) -> pd.DataFrame:
    """Rank of every team on every measure, one row per (year, constructor_id)."""
    years = sorted({y for _, a, b in WINDOWS for y in range(a, b + 1)})
    raw = read_sql(engine, """
        SELECT r."year", d."race_id", d."type", d."constructor_id",
               d."position_number", d."position_text",
               d."race_reason_retired" AS reason,
               d."qualifying_q1_millis" AS q1,
               d."pit_stop_time_millis" AS stop_ms
        FROM "race_data" d
        JOIN "race" r ON r."id" = d."race_id"
        WHERE d."type" IN ('RACE_RESULT', 'QUALIFYING_RESULT', 'PIT_STOP')
          AND r."year" = ANY(:years)""", {"years": years})
    team = ["year", "constructor_id"]

    quali = raw[(raw["type"] == "QUALIFYING_RESULT") & raw["q1"].notna()].copy()
    fastest = quali.groupby("race_id")["q1"].transform("min")
    quali["gap"] = (quali["q1"] - fastest) / fastest * 100

    race = raw[raw["type"] == "RACE_RESULT"]
    starts = race[~race["position_text"].isin(["DNQ", "DNPQ", "DNS", "DNP", "EX"])]
    entries = race[~race["position_text"].isin(["DNQ", "DNPQ", "DNP", "EX"])].copy()
    entries["failed"] = (entries["position_number"].isna() & entries["reason"].notna()
                         & ~entries["reason"].isin(INCIDENTS))

    stops = raw[(raw["type"] == "PIT_STOP") & raw["stop_ms"].notna()]
    field = stops.groupby("race_id")["stop_ms"].median()
    per_race = stops.groupby(team + ["race_id"])["stop_ms"].median().reset_index()
    per_race["gap"] = per_race["stop_ms"] - per_race["race_id"].map(field)

    values = pd.DataFrame({
        "q1_gap": quali.groupby(team)["gap"].mean(),
        "avg_finish": starts.groupby(team)["position_number"].mean(),
        "finishing_rate": starts.groupby(team)["position_number"].count()
        / starts.groupby(team).size(),
        "mechanical_rate": entries.groupby(team)["failed"].mean(),
        "pit_stops": per_race.groupby(team)["gap"].mean(),
    }).astype(float).round(9)  # so equal values tie despite float noise

    return pd.DataFrame({
        m: values[m].groupby(level="year").rank(
            method="min", ascending=(m != "finishing_rate"))
        for m in MEASURES})


def _independent_rank(engine, climb, year, from_year, measure) -> int:
    ranks = _independent_season_ranks(engine)
    return int(ranks.loc[(year, _constructor(climb, year, from_year)), measure])


def _independent_best(changes: dict) -> set:
    """The causes with the largest improvement; none if nothing improved."""
    best = max(changes[c] for c in CAUSES)
    return {c for c in CAUSES if changes[c] == best} if best > 0 else set()


def _marked(frame, column) -> dict:
    return {(climb, int(year)): set(rows.loc[rows[column].astype(bool), "measure"])
            for (climb, year), rows in frame.groupby(["climb", "from_year"])}


def _haas(frame) -> pd.DataFrame:
    return frame[(frame["climb"] == "Haas") & (frame["from_year"] == 2017)].set_index("measure")


def test_ac17_season_ranks_reconcile_to_race_data_rebuild(engine):
    frame = climb_ranks(engine)
    on_screen = {(r.climb, int(r.from_year), int(r.year), r.measure): int(r.rank)
                 for r in frame.itertuples(index=False)}
    independent = {
        (climb, a, year, m): _independent_rank(engine, climb, year, a, m)
        for climb, a, b in WINDOWS for year in range(a, b + 1) for m in MEASURES}
    assert on_screen == independent
    assert len(frame) == len(independent)


def test_ac18_changes_reconcile_to_race_data_rebuild(engine):
    frame = climb_changes(engine)
    on_screen = {
        (r.climb, int(r.from_year), int(r.to_year), r.measure):
        (int(r.from_rank), int(r.to_rank), int(r.change), bool(r.changed_most))
        for r in frame.itertuples(index=False)}
    independent = {}
    for climb, a, b in WINDOWS:
        before = {m: _independent_rank(engine, climb, a, a, m) for m in MEASURES}
        after = {m: _independent_rank(engine, climb, b, a, m) for m in MEASURES}
        change = {m: before[m] - after[m] for m in MEASURES}
        best = _independent_best(change)
        for m in MEASURES:
            independent[(climb, a, b, m)] = (before[m], after[m], change[m], m in best)
    assert on_screen == independent
    assert len(frame) == len(independent)


def test_ac21_improved_first_reconciles_to_race_data_rebuild(engine):
    frame = climb_improved_first(engine)
    on_screen = {
        (r.climb, int(r.from_year), int(r.middle_year), r.measure):
        (int(r.from_rank), int(r.middle_rank), int(r.change), bool(r.improved_first))
        for r in frame.itertuples(index=False)}
    independent = {}
    for climb, a, b in WINDOWS:
        if b - a != 2:
            continue
        before = {m: _independent_rank(engine, climb, a, a, m) for m in MEASURES}
        middle = {m: _independent_rank(engine, climb, a + 1, a, m) for m in MEASURES}
        change = {m: before[m] - middle[m] for m in MEASURES}
        best = _independent_best(change)
        for m in MEASURES:
            independent[(climb, a, a + 1, m)] = (before[m], middle[m], change[m], m in best)
    assert on_screen == independent
    assert len(frame) == len(independent)


def test_ac17_haas_2017_to_2018_ranks_and_q1_gap_changed_most(engine):
    haas = _haas(climb_changes(engine))
    shown = {m: (int(haas.loc[m, "from_rank"]), int(haas.loc[m, "to_rank"])) for m in haas.index}
    assert shown == {
        "q1_gap": (9, 4),
        "avg_finish": (8, 6),
        "finishing_rate": (5, 6),
        "mechanical_rate": (6, 4),
        "pit_stops": (8, 10),
    }
    assert set(haas.index[haas["changed_most"].astype(bool)]) == {"q1_gap"}


def test_ac18_cause_that_changed_most_for_all_twelve_climbs(engine):
    assert _marked(climb_changes(engine), "changed_most") == {
        ("Red Bull", 2006): {"pit_stops"},
        ("Williams", 2006): {"finishing_rate"},
        ("Honda to Brawn", 2008): {"q1_gap"},
        ("Red Bull", 2008): {"q1_gap"},
        ("Renault", 2009): {"q1_gap", "pit_stops"},
        ("Williams", 2013): {"q1_gap"},
        ("Renault", 2016): {"q1_gap", "finishing_rate"},
        ("Haas", 2017): {"q1_gap"},
        ("McLaren", 2017): {"finishing_rate"},
        ("Racing Point", 2019): {"q1_gap"},
        ("Aston Martin", 2022): {"q1_gap"},
        ("Williams", 2024): {"mechanical_rate"},
    }


def test_ac18_average_finish_is_shown_but_never_marked(engine):
    frame = climb_changes(engine)
    finish = frame[frame["measure"] == "avg_finish"]
    assert len(finish) == 12
    assert finish[["from_rank", "to_rank", "change"]].notna().all().all()
    assert not finish["changed_most"].astype(bool).any()


def test_ac21_improved_first_for_the_two_season_climbs(engine):
    frame = climb_improved_first(engine)
    assert _marked(frame, "improved_first") == {
        ("Renault", 2016): {"q1_gap"},
        ("McLaren", 2017): {"finishing_rate"},
    }
    first = frame[frame["improved_first"].astype(bool)]
    assert {(r.climb, int(r.middle_year), int(r.from_rank), int(r.middle_rank))
            for r in first.itertuples(index=False)} == {
        ("Renault", 2017, 9, 6),
        ("McLaren", 2018, 10, 4),
    }
