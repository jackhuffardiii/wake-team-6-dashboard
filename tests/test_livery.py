"""The team's livery (design.md, Make it yours): carbon black, Haas red, bright
white. No new numbers on screen, so no reconciliation; these tests hold the
look to the style rules: the theme file matches dashboard/charts.py, and text
and fills keep the contrast design.md promises."""

import tomllib
from pathlib import Path

import pytest

from dashboard import charts

CONFIG = tomllib.loads((Path(__file__).resolve().parent.parent / ".streamlit" / "config.toml").read_text())["theme"]


def _luminance(color: str) -> float:
    channels = [int(color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    hi, lo = sorted([_luminance(a), _luminance(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_theme_file_matches_the_chart_colors():
    assert CONFIG["primaryColor"] == charts.ACCENT
    assert CONFIG["backgroundColor"] == charts.BACKGROUND
    assert CONFIG["secondaryBackgroundColor"] == charts.PANEL
    assert CONFIG["textColor"] == charts.TEXT


def test_the_livery_is_carbon_black_with_bright_white_text():
    assert _luminance(charts.BACKGROUND) < 0.005
    assert charts.TEXT == "#FFFFFF"
    assert charts.ACCENT == "#E6002D"  # Haas is always Haas red


@pytest.mark.parametrize("text", [charts.TEXT, charts.TEXT_DIM])
@pytest.mark.parametrize("ground", [charts.BACKGROUND, charts.PANEL, charts.ACCENT_TINT])
def test_text_keeps_4_5_to_1(text, ground):
    assert contrast(text, ground) >= 4.5


@pytest.mark.parametrize("fill", [charts.ACCENT, charts.PURPLE, charts.NEUTRAL, charts.YELLOW])
def test_fills_keep_3_to_1(fill):
    assert contrast(fill, charts.BACKGROUND) >= 3


def test_white_on_a_red_button_keeps_4_5_to_1():
    assert contrast(charts.TEXT, charts.ACCENT) >= 4.5
