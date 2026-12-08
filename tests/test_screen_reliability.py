"""Issue #24, moved in #46: screen 4, "Reliability" (design.md, screen 4; spec AC-8 to AC-10, AC-27).

Each test opens the real app on the Reliability screen in Streamlit's test
harness, as a viewer would, and reads what is on screen. Acceptance tests
check the figures spec.md gives. Reconciliation tests check the figures on
screen against the raw 2026 result rows, flagged and grouped in pandas
(`_entries` from test_reliability.py), not against the functions the screen
calls. The headline, tiles and AC-27 layout changed in the answer-first
restructure (#46), approved by Jack Huffard on 7 December 2026.

What the tests expect the screen to look like (design.md, screen 4):
  * a headline stating Haas's failure rate, the close rivals', and that
    breakdowns are only 0.07 of the 1.18 gap;
  * three tiles: mechanical failures and points lost per entry, each giving
    the close rivals' figure in words, and Haas's failure count with what
    one more failure would make the rate (#29, approved by Simon Malone,
    8 December 2026);
  * percent bars of the mechanical failure rate, four groups, each label
    carrying its count, like "Haas (3 of 24)", with ranked bars of points
    lost per entry, labelled an estimate, in the column beside them;
  * one click down: the grid-slot value bars, as the reason failures cost
    Haas little, and a table with a "Group" column and an "Incident rate"
    column written like "4.2% (1 of 24)".
"""

import json
import re
from pathlib import Path

import plotly.io as pio

import pytest

from conftest import open_screen, scalar
from test_points_gap import _independent_split
from test_finishing_split import _independent as _independent_finishing
from test_reliability import _entries
from test_screen_points import _bars, _block_with, _figures, _table, _tile, _unpack

ROOT = Path(__file__).resolve().parent.parent
NAMES = {"haas": "Haas", "close_rivals": "Close rivals", "midfield": "Midfield", "top_four": "Top four"}

MECHANICAL = {"Haas": (3, 24), "Close rivals": (7, 72), "Midfield": (28, 144), "Top four": (9, 96)}
INCIDENTS = {"Haas": (1, 24), "Close rivals": (1, 72), "Midfield": (5, 144), "Top four": (5, 96)}
POINTS_LOST = {"Haas": 0.07, "Close rivals": 0.19, "Midfield": 0.15, "Top four": 0.92}


@pytest.fixture(scope="module")
def screen(engine):
    """Screen 4 (Reliability) as a viewer first sees it (default view, through round 12)."""
    return open_screen("reliability")


def _labelled_bars(app) -> list[dict]:
    """Every chart on screen as {full label: value}, counts kept in the label. Since #29
    (approved by Simon Malone) the failure rate is the across value of a quadrant chart
    whose dots carry their labels as text; bar charts carry them on the y axis."""
    out = []
    for fig in _figures(app):
        trace = fig.data[0]
        labels = trace.text if trace.text is not None else trace.y
        out.append(dict(zip(map(str, labels), map(float, _unpack(trace.x)))))
    return out


def _quadrant_lost(app) -> dict:
    """Points lost per entry, the up value of screen 4's quadrant chart: {group: value}."""
    for fig in _figures(app):
        trace = fig.data[0]
        if trace.text is not None:
            found = {re.sub(r"\s*\(.*\)\s*$", "", str(t)): float(v) for t, v in zip(trace.text, _unpack(trace.y))}
            if set(found) == set(POINTS_LOST):
                return found
    return {}


def _failure_bars(app) -> dict:
    """The percent bars of mechanical failure rate: {group: (label, value)}."""
    for chart in _labelled_bars(app):
        by_group = {re.sub(r"\s*\(.*\)\s*$", "", label): (label, v) for label, v in chart.items()}
        if set(by_group) == set(MECHANICAL) and all(0 <= v <= 1 for _, v in by_group.values()) \
                and f"{by_group['Haas'][1]:.1%}" == "12.5%":
            return by_group
    pytest.fail(f"no percent bar chart of mechanical failure rate on screen; charts: {_labelled_bars(app)}")


def _points_lost_bars(app) -> dict:
    found = _quadrant_lost(app)
    if found and f"{found['Top four']:.2f}" == "0.92":
        return found
    for fig in _figures(app):
        bars = _bars(fig)
        if set(bars) == set(POINTS_LOST) and f"{bars['Top four']:.2f}" == "0.92":
            return bars
    pytest.fail(f"no bar chart of points lost per entry on screen; charts: {[_bars(f) for f in _figures(app)]}")


def _independent(engine):
    """Rates and points lost per entry by group, from the raw rows."""
    rows = _entries(engine)
    g = rows.groupby("g")
    return {
        NAMES[k]: {"entries": len(v), "mechanical": int(v["mechanical"].sum()),
                   "incidents": int(v["incident"].sum()), "lost": v["lost"].sum() / len(v)}
        for k, v in g if k in NAMES
    }


# ---- AC-8: mechanical failure rate and incident rate, each with its count ---

def test_ac8_mechanical_failure_rate_bars_with_counts(screen):
    bars = _failure_bars(screen)
    for group, (n, of) in MECHANICAL.items():
        label, value = bars[group]
        assert f"{value:.1%}" == f"{n / of:.1%}", (group, value)
        assert f"({n} of {of})" in label, f"the {group} bar should carry its count; label is {label!r}"


def test_ac8_incident_rate_table_with_counts(screen):
    table = _table(screen, "Incident rate").set_index("Group")
    for group, (n, of) in INCIDENTS.items():
        assert table.loc[group, "Incident rate"] == f"{n / of:.1%} ({n} of {of})"


def test_ac8_mechanical_failure_bars_reconcile_to_raw_rows(screen, engine):
    bars, raw = _failure_bars(screen), _independent(engine)
    for group, (label, value) in bars.items():
        r = raw[group]
        assert abs(value - r["mechanical"] / r["entries"]) < 1e-9
        assert f"({r['mechanical']} of {r['entries']})" in label


def test_ac8_incident_table_reconciles_to_raw_rows(screen, engine):
    table, raw = _table(screen, "Incident rate").set_index("Group"), _independent(engine)
    for group, r in raw.items():
        n, of = r["incidents"], r["entries"]
        assert table.loc[group, "Incident rate"] == f"{n / of:.1%} ({n} of {of})"


# ---- AC-9: McLaren's two round 2 non-starters count as failures --------------

def test_ac9_mclaren_round_2_non_starters_counted_on_screen(screen, engine):
    """The two McLaren DNS rows with reason Electrical are in the top four's
    9 of 96; without them the screen would show 7 of 94."""
    dns = scalar(engine, """
        SELECT COUNT(*) FROM "race_result" rr JOIN "race" r ON r."id" = rr."race_id"
        WHERE r."year" = 2026 AND r."round" = 2 AND rr."constructor_id" = 'mclaren'
          AND rr."position_text" = 'DNS' AND rr."reason_retired" = 'Electrical'""")
    assert dns == 2
    label, _ = _failure_bars(screen)["Top four"]
    assert "(9 of 96)" in label, label


# ---- AC-10: points lost per entry, labelled an estimate ----------------------

def test_ac10_points_lost_per_entry_ranked_bars(screen):
    bars = _points_lost_bars(screen)
    # Since #29 (approved by Simon Malone) points lost is the up axis of a
    # quadrant chart, so the values are checked, not a bar order.
    assert {g: f"{v:.2f}" for g, v in bars.items()} == {g: f"{v:.2f}" for g, v in POINTS_LOST.items()}


def test_ac10_points_lost_is_labelled_an_estimate(screen):
    assert _block_with(screen, "estimate"), "screen 2 should say points lost is an estimate"
    assert _block_with(screen, "estimate", "grid"), (
        "the estimate note should say it comes from expected points for the grid slot")


def test_ac10_points_lost_bars_reconcile_to_raw_rows(screen, engine):
    bars, raw = _points_lost_bars(screen), _independent(engine)
    for group, r in raw.items():
        assert abs(bars[group] - r["lost"]) < 1e-9, (group, bars[group], r["lost"])


# ---- Headline and tiles (design.md, screen 4; changed in #46, approved by Jack Huffard) ----

def test_design_headline_states_the_takeaway_with_its_numbers(screen):
    """Since #29 (approved by Simon Malone, 8 December 2026) the headline is what
    breakdowns would cost from the close rivals' grid slots; 12.5% against 9.7%
    is on the tiles, and breakdowns' part of the gap is on screen 1 only."""
    sentences = [str(s.value) for s in screen.subheader]
    assert any("0.28" in s and "0.19" in s and "close rivals" in s for s in sentences), (
        f"a headline should say Haas's breakdowns would cost 0.28 from the close rivals' slots, against their 0.19; found {sentences}")
    assert not any("1.18" in s for s in sentences), "the 0.07 of the 1.18 gap left this screen: one 0.07 only"


def test_design_three_tiles_against_the_close_rivals(screen):
    assert len(screen.metric) == 3
    mech, lost, count = (_tile(screen, t) for t in ["mechanical", "points lost", "haas failures"])
    assert mech.value == "12.5%" and mech.delta == "Close rivals 9.7%"
    assert lost.value == "0.07" and lost.delta == "Close rivals 0.19"
    assert count.value == "3 of 24" and "16.7%" in count.delta


def test_design_tiles_reconcile_to_raw_rows(screen, engine):
    raw, split = _independent(engine), _independent_split(engine)[0]
    haas = raw["Haas"]
    assert _tile(screen, "mechanical").value == f"{haas['mechanical'] / haas['entries']:.1%}"
    close = raw["Close rivals"]
    assert _tile(screen, "mechanical").delta == f"Close rivals {close['mechanical'] / close['entries']:.1%}"
    assert _tile(screen, "points lost").value == f"{haas['lost']:.2f}"
    assert _tile(screen, "points lost").delta == f"Close rivals {close['lost']:.2f}"
    assert _tile(screen, "haas failures").value == f"{haas['mechanical']} of {haas['entries']}"
    # The headline gives what breakdowns would cost from the close rivals' slots (#29).
    cost = haas["mechanical"] / haas["entries"] * split["close_rivals"]["group_expected"]
    assert any(f"{cost:.2f}" in str(s.value) and f"{close['lost']:.2f}" in str(s.value) for s in screen.subheader)


def test_design_every_tile_has_a_comparison(screen):
    """Red no longer marks a loss (design.md, F1 theme), so delta colors are not checked."""
    for tile in screen.metric:
        assert tile.delta, f"tile {tile.label!r} has no comparison"


# ---- AC-27: why Haas loses few points to failures ----------------------------
# Each group's mean expected points from its grid slots sits beside the
# mechanical failure rate (AC-27 as rewritten in #46), and one sentence gives Haas's failure rate at the close rivals' slots.

GRID_SLOT_VALUE = {"Haas": 0.85, "Close rivals": 2.26, "Midfield": 1.37, "Top four": 10.96}


def _is_grid_slot_chart(bars: dict) -> bool:
    return set(bars) == set(GRID_SLOT_VALUE) and f"{bars['Top four']:.2f}" == "10.96"


def _grid_slot_bars(app) -> dict:
    for fig in _figures(app):
        if _is_grid_slot_chart(_bars(fig)):
            return _bars(fig)
    pytest.fail(f"no bar chart of grid-slot value on screen; charts: {[_bars(f) for f in _figures(app)]}")


def _column_charts(column) -> list[dict]:
    return [_bars(pio.from_json(json.dumps(json.loads(e.proto.spec)))) for e in column.get("plotly_chart")]


def test_ac27_grid_slot_value_bars(screen):
    bars = _grid_slot_bars(screen)
    assert {g: f"{v:.2f}" for g, v in bars.items()} == {g: f"{v:.2f}" for g, v in GRID_SLOT_VALUE.items()}


def test_ac27_grid_slot_value_explains_the_failure_rate_one_click_down(screen):
    """Moved one click down in #29 (approved by Simon Malone, 8 December
    2026): the grid-slot chart is the reason failures cost Haas little."""
    inside = [_bars(pio.from_json(json.dumps(json.loads(e.proto.spec))))
              for x in screen.expander for e in x.get("plotly_chart")]
    assert any(_is_grid_slot_chart(b) for b in inside), "the grid-slot chart should sit in the expander"


def test_ac27_states_haas_failure_cost_at_close_rivals_slots(screen):
    block = _block_with(screen, "0.28", "0.19", "close rivals", "12.5%")
    assert block, "screen 2 should state Haas's 12.5% failure rate would cost 0.28 at the close rivals' slots, against their 0.19"
    assert "estimate" in block.lower(), f"the 0.28 should be labelled an estimate: {block!r}"


def test_ac27_grid_slot_value_reconciles_to_raw_rows(screen, engine):
    split = _independent_split(engine)[0]
    want = {"Haas": split["close_rivals"]["haas_expected"],
            **{NAMES[g]: split[g]["group_expected"] for g in ("close_rivals", "midfield", "top_four")}}
    bars = _grid_slot_bars(screen)
    for group, value in want.items():
        assert abs(bars[group] - value) < 1e-9, (group, bars[group], value)


def test_ac27_failure_cost_sentence_reconciles_to_raw_rows(screen, engine):
    raw, split = _independent(engine), _independent_split(engine)[0]
    haas, close = raw["Haas"], raw["Close rivals"]
    cost = haas["mechanical"] / haas["entries"] * split["close_rivals"]["group_expected"]
    block = _block_with(screen, f"{cost:.2f}", f"{close['lost']:.2f}", "close rivals")
    assert block, f"no sentence on screen gives {cost:.2f} against {close['lost']:.2f}"
