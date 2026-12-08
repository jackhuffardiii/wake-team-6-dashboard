"""Make it yours: screen 2's starting grid filled with the 2026 teams
(asked for by Jack Huffard, 7 December 2026).

The teams are ranked by average qualifying position, best first, and each
takes two slots in turn: the best team P1 and P2, the next P3 and P4, and so
on. Each car is drawn in its team's livery, and each slot's label names the
team. Reconciliation: the ranking equals one rebuilt from the raw
qualifying rows in pandas, never through dashboard/metrics.py.
"""

import pytest

from conftest import open_screen
from dashboard import metrics
from dashboard.metrics import read_sql
from test_screen_points import _figures


def _independent(engine, rnd: int):
    rows = read_sql(engine, """
        SELECT q."constructor_id", c."name", r."round", q."position_number"::float8 AS pos
        FROM "qualifying_result" q
        JOIN "race" r ON r."id" = q."race_id"
        JOIN "constructor" c ON c."id" = q."constructor_id"
        WHERE r."year" = 2026 AND q."position_number" IS NOT NULL""")
    rows = rows[rows["round"] <= rnd]
    avg = rows.groupby(["constructor_id", "name"])["pos"].mean().reset_index()
    return avg.sort_values(["pos", "constructor_id"]).reset_index(drop=True)


@pytest.mark.parametrize("rnd", [6, 12])
def test_team_average_qualifying_position_reconciles_to_qualifying_rows(engine, rnd):
    got = getattr(metrics, "team_average_qualifying_position")(engine, through_round=rnd)
    want = _independent(engine, rnd)
    assert list(got["constructor_id"]) == list(want["constructor_id"])
    assert list(got["average_position"]) == pytest.approx(list(want["pos"]), abs=1e-9)


@pytest.mark.parametrize("rnd", [6, 12])
def test_each_team_takes_two_slots_in_order_of_its_average(engine, rnd):
    app = open_screen("speed", rnd)
    grid = next(f for f in _figures(app) if any(a.name == "P1" for a in f.layout.annotations))
    labels = {a.name: a.text for a in grid.layout.annotations if a.name and a.name.startswith("P")}
    for i, team in enumerate(_independent(engine, rnd)["name"]):
        for slot in (2 * i + 1, 2 * i + 2):
            assert labels[f"P{slot}"].startswith(f"{team} · "), (slot, labels[f"P{slot}"], team)



@pytest.mark.parametrize("rnd", [6, 12])
def test_sections_are_labelled_and_split_by_dotted_lines(engine, rnd):
    """Make it yours (Jack Huffard, 8 December 2026): the top four's run of
    teams, then the close rivals' and Haas's, then the rest, each labelled,
    with a dotted line through the gap after each section but the last."""
    app = open_screen("speed", rnd)
    grid = next(f for f in _figures(app) if any(a.name == "P1" for a in f.layout.annotations))
    group = dict(zip(*[metrics.comparison_groups(engine, through_round=rnd)[c]
                       for c in ("constructor_id", "group")]))
    order = [group[c] for c in _independent(engine, rnd)["constructor_id"]]
    want, run = [], 0
    for label, members in (("Top four", {"top_four"}), ("Close rivals and Haas", {"close_rivals", "haas"})):
        start = run
        while run < len(order) and order[run] in members:
            run += 1
        if run > start:
            want.append((label, 2 * run))
    if run < len(order):
        want.append(("Back of the grid", 2 * len(order)))
    labels = [a.text.replace("<br>", " ") for a in grid.layout.annotations if (a.name or "").startswith("section ")]
    assert labels == [label for label, _ in want]
    lines = [s for s in grid.layout.shapes if s.type == "path" and s.line.dash == "dot"]
    assert len(lines) == len(want) - 1
    for line, (_, last) in zip(lines, want):  # just behind the left car of the last row
        assert f" {last // 2 - 0.55} " in line.path, (line.path, last)


def test_no_group_average_chips_on_the_grid(engine):
    """The four group averages came off the grid (Jack Huffard, 8 December 2026)."""
    grid = next(f for f in _figures(open_screen("speed")) if any(a.name == "P1" for a in f.layout.annotations))
    assert not grid.data, [t.name for t in grid.data]
