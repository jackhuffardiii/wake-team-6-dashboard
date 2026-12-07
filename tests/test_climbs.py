"""Issue #21: climbs from 7th or lower to 5th or higher (screen 4), data side.

The reconciliation test pulls the raw standings, rename links and names with
their own SQL and rebuilds the list season by season in plain Python. The
acceptance tests check the climbs spec.md gives for AC-15, AC-16 and AC-23.
"""

from dashboard.metrics import climbs, read_sql

SPEC_CLIMBS = {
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
}


def _listed(frame) -> list:
    return [(c, int(a), int(b)) for c, a, b in
            zip(frame["climb"], frame["from_year"], frame["to_year"])]


def _independent_climbs(engine) -> set:
    """(label, from_year, to_year, from_position, to_position) for every climb."""
    standings = read_sql(engine, """
        SELECT "year", "constructor_id", "position_number"
        FROM "season_constructor_standing"
        WHERE "year" BETWEEN 2006 AND 2025 AND "position_number" IS NOT NULL""")
    links = read_sql(engine, """
        SELECT "constructor_id", "other_constructor_id", "year_from", "year_to"
        FROM "constructor_chronology" """)
    names = read_sql(engine, 'SELECT "id", "name" FROM "constructor"')
    name = dict(zip(names["id"], names["name"]))

    def team(constructor, year):
        """Every name in the lineage this season belongs to, as one key."""
        hit = links[(links["other_constructor_id"] == constructor)
                    & (links["year_from"] <= year)
                    & (links["year_to"].fillna(9999) >= year)]
        if hit.empty:
            return frozenset([constructor])
        owner = hit["constructor_id"].iloc[0]
        return frozenset(links.loc[links["constructor_id"] == owner, "other_constructor_id"])

    seasons = {}
    for year, constructor, position in standings.itertuples(index=False):
        seasons.setdefault(team(constructor, year), {})[int(year)] = (int(position), constructor)

    found = set()
    for by_year in seasons.values():
        for year, (position, constructor) in by_year.items():
            if position < 7:
                continue
            for later in (year + 1, year + 2):
                if later not in by_year:
                    continue
                if by_year[later][0] <= 5:
                    between = [by_year[y][0] for y in range(year + 1, later) if y in by_year]
                    # A later season at 7th or lower would be the one to count from.
                    if all(p < 7 for p in between):
                        first, last = name[constructor], name[by_year[later][1]]
                        label = first if first == last else f"{first} to {last}"
                        found.add((label, year, later, position, by_year[later][0]))
                    break
    return found


def test_ac15_climbs_reconcile_to_season_by_season_rebuild(engine):
    frame = climbs(engine)
    on_screen = {
        (c, int(a), int(b), int(p), int(q)) for c, a, b, p, q in
        zip(frame["climb"], frame["from_year"], frame["to_year"],
            frame["from_position"], frame["to_position"])
    }
    assert on_screen == _independent_climbs(engine)
    assert len(frame) == len(on_screen)


def test_ac15_lists_exactly_the_twelve_climbs(engine):
    listed = _listed(climbs(engine))
    assert len(listed) == 12
    assert set(listed) == SPEC_CLIMBS


def test_ac15_force_india_excluded_2018_row_is_ignored(engine):
    frame = climbs(engine)
    assert frame[["from_position", "to_position"]].notna().all().all()
    assert "force-india" not in set(frame["from_constructor_id"]) | set(frame["to_constructor_id"])
    racing_point = frame[frame["climb"] == "Racing Point"]
    assert _listed(racing_point) == [("Racing Point", 2019, 2020)]


def test_ac16_williams_climb_starts_in_2013_not_2012(engine):
    frame = climbs(engine)
    williams = frame[(frame["from_constructor_id"] == "williams")
                     & (frame["to_year"] == 2014)]
    assert _listed(williams) == [("Williams", 2013, 2014)]
    assert int(williams["from_position"].iloc[0]) == 9
    assert int(williams["to_position"].iloc[0]) == 3


def test_ac23_honda_and_brawn_are_one_climb(engine):
    frame = climbs(engine)
    honda = frame[(frame["from_constructor_id"] == "honda")
                  | (frame["to_constructor_id"] == "brawn")]
    assert _listed(honda) == [("Honda to Brawn", 2008, 2009)]
    row = honda.iloc[0]
    assert (row["from_constructor_id"], row["to_constructor_id"]) == ("honda", "brawn")
    assert row["team_id"] == "mercedes"
    assert (int(row["from_position"]), int(row["to_position"])) == (9, 1)
