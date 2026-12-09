"""AC-33: below round 5 the 2026 grid-slot curve has too few starts, so every
figure built on it gives way to a note and every other figure still shows."""

import pytest

from conftest import open_screen

PAGES = {1: "points", 2: "speed", 3: "race-pace", 4: "reliability"}
NOTE = "at least five rounds"
# Text that only a curve-based figure writes, per screen.
CURVE_TEXT = {
    1: ["Starting position cost", "Put 2027 money", "Gap to the close rivals", "Gap to the midfield",
        "grid-slot curve", "of which starting position"],
    2: ["points per start"],
    3: ["Gained in the race", "Lost in the race", "Race pace gains", "Race pace costs", "the race is worth"],
    4: ["Points lost per entry", "points lost per entry", "would cost", "points lost to failures"],
}


def _text(app) -> str:
    parts = [str(e.value) for e in list(app.subheader) + list(app.caption) + list(app.markdown)]
    parts += [str(m.label) for m in app.metric]
    parts += [str(c) for df in app.dataframe for c in df.value.columns]
    parts += [str(x.value) for x in app.get("plotly_chart")]
    return "\n".join(parts)


@pytest.mark.parametrize("rnd", [1, 4])
@pytest.mark.parametrize("screen", [1, 2, 3, 4])
def test_ac33_early_rounds_show_curve_note(engine, screen, rnd):
    app = open_screen(PAGES[screen], rnd)
    assert not app.exception
    assert any(NOTE in str(i.value) for i in app.info), f"screen {screen} round {rnd}: no curve note"
    text = _text(app)
    found = [t for t in CURVE_TEXT[screen] if t in text]
    assert not found, f"screen {screen} round {rnd} still shows curve-based text: {found}"
    assert len(app.metric) >= 2, "the other figures must still show"


@pytest.mark.parametrize("rnd", [5, 12])
@pytest.mark.parametrize("screen", [1, 2, 3, 4])
def test_ac33_round_5_unchanged(engine, screen, rnd):
    app = open_screen(PAGES[screen], rnd)
    assert not app.exception
    assert not any(NOTE in str(i.value) for i in app.info)
    text = _text(app)
    marker = {1: "Starting position cost", 2: "points per start", 3: "Race pace", 4: "Points lost per entry"}[screen]
    assert marker in text, f"screen {screen} round {rnd} lost its curve-based figure"
