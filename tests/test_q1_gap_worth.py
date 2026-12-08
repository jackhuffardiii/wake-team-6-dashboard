"""What Haas's Q1 gap to its close rivals is worth, in grid places and points
(asked for by Jack Huffard, 8 December 2026).

Counterfactual: take the gap off every Haas Q1 lap, leave every other car's
time as it is, and re-rank each race. The places gained move Haas's
qualifying position up, and the 2026 grid-slot curve (screen 1's) turns old
and new slots into points per start. Reconciliation: rebuilt from the raw
qualifying and result rows in pandas, never through dashboard/metrics.py.
"""

import pytest

from conftest import open_screen
from dashboard import metrics
from dashboard.metrics import read_sql
from test_points_gap import RACE_AT_ROUND, _raw


def _independent(engine, rnd: int) -> dict:
    q = read_sql(engine, """
        SELECT q."race_id", q."constructor_id", q."q1_millis"::float8 AS q1,
               q."position_number"::float8 AS pos
        FROM "qualifying_result" q JOIN "race" r ON r."id" = q."race_id"
        WHERE r."year" = 2026 AND r."round" <= :rnd AND q."q1_millis" IS NOT NULL""", {"rnd": rnd})
    standing = read_sql(engine, f"""
        SELECT "constructor_id", "position_number" FROM "race_constructor_standing"
        WHERE "race_id" = {RACE_AT_ROUND}""", {"rnd": rnd})
    close = set(standing.loc[standing["position_number"].between(5, 8), "constructor_id"]) - {"haas"}
    q["gap"] = (q["q1"] - q.groupby("race_id")["q1"].transform("min")) / 1000
    shift = q.loc[q["constructor_id"] == "haas", "gap"].mean() - q.loc[q["constructor_id"].isin(close), "gap"].mean()

    raw = _raw(engine, rnd)
    curve = raw[(raw["year"] == 2026) & raw["grid"].notna()].groupby("grid")["pts"].mean()
    places, points = [], []
    for _, h in q[(q["constructor_id"] == "haas") & q["pos"].notna()].iterrows():
        race = q[q["race_id"] == h["race_id"]]
        gained = int((race["q1"] < h["q1"]).sum() - (race["q1"] < h["q1"] - shift * 1000).sum())
        places.append(gained)
        points.append(curve.get(max(h["pos"] - gained, 1)) - curve.get(h["pos"]))
    return {"gap_seconds": shift, "car_races": len(places),
            "places": sum(places) / len(places), "points": sum(points) / len(points)}


@pytest.mark.parametrize("rnd", [6, 12])
def test_q1_gap_worth_reconciles_to_qualifying_rows(engine, rnd):
    got = getattr(metrics, "q1_gap_worth")(engine, through_round=rnd).iloc[0]
    want = _independent(engine, rnd)
    assert int(got["car_races"]) == want["car_races"]
    for col in ("gap_seconds", "places", "points"):
        assert float(got[col]) == pytest.approx(want[col], abs=1e-9), col


def test_screen_2_headline_says_what_the_gap_is_worth(engine):
    want = _independent(engine, 12)
    headline = str(open_screen("speed", 12).subheader[0].value)
    assert f"{want['places']:.2f} grid places" in headline, headline
    assert f"{want['points']:.2f} points per start" in headline, headline


def test_no_worth_when_haas_is_quicker(engine):
    """Through round 4 Haas is quicker than its close rivals in Q1: nothing to close."""
    headline = str(open_screen("speed", 4).subheader[0].value)
    assert "grid places" not in headline, headline
