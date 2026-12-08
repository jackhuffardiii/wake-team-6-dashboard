"""Screen 2's starting grid: each slot labelled with what a start from it is
worth (asked for by Jack Huffard, 7 December 2026), on the curve from 2025
and 2026 so far, since 2026 alone has too few starts per slot.

The label beside every car (named "P5", text like "Alpine · 6.21 pts") must equal the mean Grand Prix
points of the 2025 and 2026 starts from that slot, re-worked from the raw result rows;
a slot nobody started from shows a dash.
"""

import re

import pytest

from conftest import open_screen
from test_points_gap import _raw
from test_screen_points import _figures


@pytest.mark.parametrize("rnd", [6, 12])
def test_every_grid_slot_shows_its_points_and_reconciles_to_result_rows(engine, rnd):
    app = open_screen("speed", rnd)
    grid = next(f for f in _figures(app) if any(a.name == "P1" for a in f.layout.annotations))
    shown = {}  # slot: its points, the last part of the label named for the slot
    for a in grid.layout.annotations:
        m = re.fullmatch(r"P(\d+)", a.name or "")
        if m:
            shown[int(m[1])] = a.text.split(" · ")[-1]
    assert sorted(shown) == list(range(1, 23)), f"every slot P1 to P22 needs a label: {sorted(shown)}"

    raw = _raw(engine, rnd)
    want = raw[(raw["year"] >= 2025) & raw["grid"].notna()].groupby("grid")["pts"].mean()
    for slot, label in shown.items():
        if slot in {int(g) for g in want.index}:
            assert label == f"{want[float(slot)]:.2f} pts", (slot, label)
        else:
            assert label == "—", (slot, label)
