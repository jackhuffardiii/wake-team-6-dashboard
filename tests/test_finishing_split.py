"""Issue #46: finishing cost split by cause (spec, "Finishing cost by cause"; AC-28).

`finishing_cost_by_cause` returns one row per comparison group (`close_rivals`,
`midfield`) and cause (`breakdowns`, `crashes`, `no_reason`), with `cost`:
(Haas's share of starts ending that way minus the group's) times Haas's
points per classified start, unrounded.

The reconciliation tests rebuild each part from the raw 2026 result rows
(`_entries` from test_reliability.py, groups read from the standings table),
not from the functions in dashboard/metrics.py.
"""

import pytest

from dashboard import metrics
from dashboard.metrics import finishing_cost
from test_reliability import _entries

ROUNDS = [1, 6, 12]
CAUSES = ("breakdowns", "crashes", "no_reason")


def _independent(engine, rnd):
    """{(group, cause): cost} worked out from raw starts in pandas."""
    rows = _entries(engine, rnd)
    starts = rows[rows["position_text"] != "DNS"].copy()
    starts["no_reason"] = starts["position_number"].isna() & starts["reason_retired"].isna()
    share = {
        g: {
            "breakdowns": s["mechanical"].mean(),
            "crashes": s["incident"].mean(),
            "no_reason": s["no_reason"].mean(),
        }
        for g, s in starts.groupby("g")
    }
    haas = starts[starts["g"] == "haas"]
    per_classified = haas["pts"].sum() / haas["position_number"].notna().sum()
    return {
        (g, c): (share["haas"][c] - share[g][c]) * per_classified
        for g in ("close_rivals", "midfield") for c in CAUSES
    }


def _got(engine, rnd=None):
    df = metrics.finishing_cost_by_cause(engine, through_round=rnd)
    return {(r["group"], r["cause"]): float(r["cost"]) for _, r in df.iterrows()}


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac28_finishing_split_reconciles_to_result_rows(engine, rnd):
    got, want = _got(engine, rnd), _independent(engine, rnd)
    assert set(got) == set(want)
    for key, value in want.items():
        assert got[key] == pytest.approx(value, abs=1e-9), key


@pytest.mark.parametrize("rnd", ROUNDS)
def test_ac28_parts_add_up_to_finishing_cost(engine, rnd):
    got = _got(engine, rnd)
    total = finishing_cost(engine, through_round=rnd).set_index("group")["cost"]
    for g in ("close_rivals", "midfield"):
        assert sum(got[(g, c)] for c in CAUSES) == pytest.approx(float(total[g]), abs=1e-9), g


def test_ac28_split_after_round_12(engine):
    got = {k: round(v, 2) for k, v in _got(engine).items()}
    assert got == {
        ("close_rivals", "breakdowns"): 0.07,
        ("close_rivals", "crashes"): 0.03,
        ("close_rivals", "no_reason"): 0.0,
        ("midfield", "breakdowns"): -0.05,
        ("midfield", "crashes"): 0.01,
        ("midfield", "no_reason"): -0.01,
    }
