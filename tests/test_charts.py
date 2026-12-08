"""The house style holds: the chart helpers draw what design.md promises.

These run without the database. They guard the rules every view relies on,
so a change to dashboard/charts.py that breaks one shows up here first.
"""

import pandas as pd
from streamlit.testing.v1 import AppTest

from dashboard import charts

REGIONS = pd.DataFrame(
    {"region": ["North", "South", "East", "West"], "sales": [80.0, 830.0, 380.0, 260.0]}
)


def test_numbers_are_written_the_house_way():
    assert charts.fmt(1234.4, "money") == "$1,234"
    assert charts.fmt(5.65, "money") == "$5.65"  # small amounts keep their cents
    assert charts.fmt(1234, "count") == "1,234"
    assert charts.fmt(0.1234, "percent") == "12.3%"
    assert charts.fmt(1.4076, "points") == "1.41"  # two decimals, as spec.md states them
    assert charts.fmt(1.4996, "seconds") == "1.50 s"


def test_split_bar_draws_costs_and_gains_from_zero():
    parts = pd.DataFrame(
        {"part": ["Finishing", "Race pace", "Starting position"], "cost": [0.09, -0.32, 1.41]}
    )
    fig = charts.split_bar(parts, "part", "cost")
    bar = fig.data[0]
    assert list(bar.y) == ["Starting position", "Finishing", "Race pace"]  # largest cost first
    assert list(bar.marker.color) == [charts.ACCENT, charts.NEUTRAL, charts.NEUTRAL]
    assert list(fig.layout.yaxis.categoryarray) == ["Race pace", "Finishing", "Starting position"]
    assert min(bar.x) < 0  # a gain stays negative, left of the zero line


def test_split_bar_value_labels_leave_room_and_do_not_overlap_category_labels():
    """Issue #23 design note: "Race pace and everything else" must not run into its value.

    A gain's value is written outside the bar, to the left of it, where the
    category names sit. The axis has to stretch past the bars so both ends have
    room for a label, and the category names must claim their own margin.
    """
    parts = pd.DataFrame(
        {"part": ["Starting position", "Race pace and everything else", "Finishing"],
         "cost": [1.41, -0.32, 0.09]}
    )
    fig = charts.split_bar(parts, "part", "cost")
    xs = list(fig.data[0].x)
    span = max(xs) - min(xs)
    assert fig.layout.xaxis.range is not None, "the value axis needs a range wider than the bars"
    low, high = fig.layout.xaxis.range
    assert low <= min(xs) - 0.2 * span  # room left of the gain for its label
    assert high >= max(xs) + 0.2 * span  # room right of the cost for its label
    assert fig.layout.yaxis.automargin is True  # category names get their own margin


def test_split_bar_has_room_for_a_value_label_on_each_side_of_zero():
    """A negative value (-0.32) sits left of its bar, a positive one right of its bar.

    Each side of zero gets as much room as the bars themselves reach, so a
    label never runs into a category name on the left or off the chart on the
    right, whichever way the parts fall.
    """
    cases = {
        "gains and costs": [1.41, -0.32, 0.09],
        "only costs": [1.41, 0.51, 0.09],
        "only gains": [-0.32, -0.20, -0.05],
    }
    for name, costs in cases.items():
        parts = pd.DataFrame({"part": ["Starting position", "Race pace and everything else", "Finishing"],
                              "cost": costs})
        fig = charts.split_bar(parts, "part", "cost")
        low, high = fig.layout.xaxis.range
        span = max(0, *costs) - min(0, *costs)
        assert low <= min(0, *costs) - 0.5 * span, f"{name}: no room left of the bars"
        assert high >= max(0, *costs) + 0.5 * span, f"{name}: no room right of the bars"
        assert fig.layout.yaxis.automargin is True


def test_ranked_bar_puts_the_largest_on_top_in_the_accent():
    fig = charts.ranked_bar(REGIONS, "region", "sales")
    bar = fig.data[0]
    assert fig.layout.yaxis.categoryorder == "total ascending"  # largest drawn on top
    assert list(bar.y) == ["South", "East", "West", "North"]
    assert list(bar.marker.color) == [charts.ACCENT] + [charts.NEUTRAL] * 3


def test_ranked_bar_can_highlight_another_item():
    fig = charts.ranked_bar(REGIONS, "region", "sales", highlight="North")
    colors = dict(zip(fig.data[0].y, fig.data[0].marker.color))
    assert colors["North"] == charts.ACCENT
    assert colors["South"] == charts.NEUTRAL


def test_ranked_bar_keeps_only_the_top_items():
    fig = charts.ranked_bar(REGIONS, "region", "sales", top=2)
    assert list(fig.data[0].y) == ["South", "East"]


def test_trend_line_labels_the_latest_value():
    months = pd.DataFrame(
        {"month": pd.to_datetime(["2026-02-01", "2026-01-01"]), "orders": [120, 100]}
    )
    fig = charts.trend_line(months, "month", "orders", kind="count")
    assert fig.layout.annotations[0].text == "120"


def test_kpi_row_shows_each_tile_with_its_comparison():
    def page():
        from dashboard import charts

        charts.kpi_row(
            [
                {"label": "Revenue", "value": 2328.6, "kind": "money", "delta": 12.9, "versus": "vs last year"},
                {"label": "Customers", "value": 59, "kind": "count"},
            ]
        )

    app = AppTest.from_function(page).run()
    assert [m.value for m in app.metric] == ["$2,329", "59"]
    assert app.metric[0].delta == "+$13 vs last year"


def test_waterfall_runs_from_zero_to_the_total():
    """Screen 1's gap as a waterfall (design.md, screen 1): costs first, largest
    on top, then gains; each part starts where the one above ended, and a total
    bar shows the gap the parts add up to."""
    parts = pd.DataFrame({"part": ["Race pace", "Breakdowns", "Starting position", "Crashes"],
                          "cost": [-0.32, 0.07, 1.41, 0.03]})
    fig = charts.waterfall(parts, "part", "cost", total_label="Gap to close rivals")
    steps, total = fig.data[0], fig.data[1]
    assert list(steps.y) == ["Starting position", "Breakdowns", "Crashes", "Race pace"]
    assert list(steps.x) == [1.41, 0.07, 0.03, -0.32]  # the parts themselves, signed
    assert [round(b, 2) for b in steps.base] == [0, 1.41, 1.48, 1.51]  # each starts where the last ended
    assert list(total.y) == ["Gap to close rivals"] and round(total.x[0], 2) == 1.19
    assert list(fig.layout.yaxis.categoryarray) == ["Gap to close rivals", "Race pace", "Crashes",
                                                    "Breakdowns", "Starting position"]  # total at the bottom


def test_waterfall_can_show_a_display_name_for_each_part():
    parts = pd.DataFrame({"part": ["Starting position", "Crashes"], "cost": [1.41, 0.03]})
    fig = charts.waterfall(parts, "part", "cost", total_label="Gap",
                           display={"Starting position": "One-lap speed"})
    ticks = dict(zip(fig.layout.yaxis.tickvals, fig.layout.yaxis.ticktext))
    assert ticks["Starting position"] == "One-lap speed" and ticks["Crashes"] == "Crashes"
    assert list(fig.data[0].y) == ["Starting position", "Crashes"]  # the data keeps the part names
