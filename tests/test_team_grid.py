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
from test_screen_points import GROUPS, _figures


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
    grid = next(f for f in _figures(app) if set(GROUPS) <= {t.name for t in f.data})
    labels = {a.name: a.text for a in grid.layout.annotations if a.name and a.name.startswith("P")}
    for i, team in enumerate(_independent(engine, rnd)["name"]):
        for slot in (2 * i + 1, 2 * i + 2):
            assert labels[f"P{slot}"].startswith(f"{team} · "), (slot, labels[f"P{slot}"], team)
