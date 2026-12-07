"""Every headline, number tile, and chart on the dashboard, in one house style.

design.md states the style rules in words; this module is where they live in
code. Views call these helpers instead of drawing charts directly, so a view
built by any teammate, in any session, looks like the rest of the dashboard.
To change the look, change the rule in design.md and the matching line here
(and the theme in .streamlit/config.toml), never one view at a time.
In Make it yours the look is the team's to change: change it here and in
design.md in the same commit.

Number kinds: "money" ($1,234, or $5.65 under $10), "count" (1,234),
"percent" (12.3%, from a fraction such as 0.123), "points" (1.41, points
per start or per entry), "seconds" (1.50 s).
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# The accent marks what the headline is about; everything else is neutral.
# Red is kept for a loss or a miss. The accent matches primaryColor in
# .streamlit/config.toml.
ACCENT = "#1F5FA8"
NEUTRAL = "#B4BAC1"
NEGATIVE = "#B23B3B"
ACCENT_TINT = "#BCD3EE"  # a light accent, for shading single table cells
TEXT = "#1F2933"

# d3 formats for chart labels, Python formats for headline numbers. Money
# under $10 keeps its cents: a $5.65 average order must not read as $6.
# Points and seconds keep two decimals, as spec.md states and checks them.
_D3 = {"money": "$,.0f", "count": ",.0f", "percent": ".1%", "cents": "$,.2f",
       "points": ",.2f", "seconds": ",.2f"}
_PY = {"money": "${:,.0f}", "count": "{:,.0f}", "percent": "{:.1%}", "cents": "${:,.2f}",
       "points": "{:,.2f}", "seconds": "{:,.2f} s"}
_SUFFIX = {"seconds": " s"}  # added after a d3 label on charts


def _kind(kind: str, largest: float) -> str:
    return "cents" if kind == "money" and abs(largest) < 10 else kind


def fmt(value, kind: str) -> str:
    """One number written the house way, for headlines and captions."""
    return _PY[_kind(kind, float(value))].format(float(value))


def ordinal(n: int) -> str:
    """A position or rank in words: 1st, 2nd, 3rd, 11th."""
    n = int(n)
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def headline(takeaway: str, note: str = "") -> None:
    """A section's headline: the takeaway as a sentence, then what it measures.

    takeaway: the answer, with its number ("The South earns 35% of sales").
    note: the metric, its period, and its filters, from the spec.
    """
    st.subheader(takeaway)
    if note:
        st.caption(note)


def kpi_row(tiles: list[dict]) -> None:
    """A row of headline numbers, each against a comparison.

    Each tile is {"label", "value", "kind"} plus, optionally, "delta" (the
    change against the comparison, same kind, written to the same precision
    as the value) and "versus" (what it is compared with, such as "vs last
    year") and "delta_text" (a comparison in words instead of a number) and "delta_color" ("inverse" when a rise is bad news, so it shows red).
    """
    for column, tile in zip(st.columns(len(tiles)), tiles):
        delta = tile.get("delta_text")  # a plain-words comparison, such as "largest part"
        if tile.get("delta") is not None:
            sign = "+" if float(tile["delta"]) >= 0 else "-"
            precision = _kind(tile["kind"], float(tile["value"]))
            delta = sign + _PY[precision].format(abs(float(tile["delta"])))
            if tile.get("versus"):
                delta += f" {tile['versus']}"
        # "inverse" turns a rise red: for a cost or a deficit, where up is bad.
        # "text" is a value already written out, such as "8 of 12".
        value = tile["value"] if tile["kind"] == "text" else fmt(tile["value"], tile["kind"])
        column.metric(tile["label"], value, delta,
                      delta_color=tile.get("delta_color", "normal"),
                      delta_arrow=tile.get("delta_arrow", "auto"))


def ranked_bar(
    df: pd.DataFrame,
    label: str,
    value: str,
    kind: str = "money",
    highlight: str | None = None,
    top: int = 10,
) -> go.Figure:
    """Items ranked by size: horizontal bars, largest at the top.

    The highlighted item (the largest, unless named) gets the accent color;
    the rest stay neutral. Each bar carries its value, so the chart needs no
    axis numbers or gridlines.
    """
    data = df.nlargest(top, value)
    focus = highlight if highlight is not None else data.iloc[0][label]
    colors = [ACCENT if item == focus else NEUTRAL for item in data[label]]
    d3 = _D3[_kind(kind, data[value].abs().max())]
    unit = _SUFFIX.get(kind, "")
    fig = px.bar(data, x=value, y=label, orientation="h")
    fig.update_traces(
        marker_color=colors,
        texttemplate=f"%{{x:{d3}}}{unit}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=f"%{{y}}: %{{x:{d3}}}{unit}<extra></extra>",
    )
    fig.update_yaxes(categoryorder="total ascending", title=None)
    fig.update_xaxes(visible=False, rangemode="tozero")
    return _house(fig, height=max(240, 34 * len(data) + 60))


def split_bar(df: pd.DataFrame, label: str, value: str, kind: str = "points") -> go.Figure:
    """Parts of a gap, some of them negative: bars from a zero line.

    Costs run right of zero, gains left, largest cost on top. The largest
    cost gets the accent color; the other parts stay neutral. Each bar
    carries its value, and a thin line marks zero.
    """
    data = df.sort_values(value, ascending=False)
    focus = data.iloc[0][label]
    colors = [ACCENT if item == focus else NEUTRAL for item in data[label]]
    d3 = _D3[_kind(kind, data[value].abs().max())]
    unit = _SUFFIX.get(kind, "")
    fig = px.bar(data, x=value, y=label, orientation="h")
    fig.update_traces(
        marker_color=colors,
        texttemplate=f"%{{x:{d3}}}{unit}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=f"%{{y}}: %{{x:{d3}}}{unit}<extra></extra>",
    )
    fig.update_yaxes(categoryorder="array", categoryarray=list(data[label])[::-1], title=None)
    # Room at both ends: a gain's value is written left of its bar, where the
    # category names sit, and a cost's value right of its bar.
    low, high = min(0, data[value].min()), max(0, data[value].max())
    pad = 0.6 * ((high - low) or 1)
    fig.update_xaxes(visible=False, range=[low - pad, high + pad])
    fig.update_yaxes(automargin=True)
    fig.add_vline(x=0, line_color=TEXT, line_width=1)
    return _house(fig, height=max(200, 34 * len(data) + 60))


def trend_line(df: pd.DataFrame, date: str, value: str, kind: str = "money") -> go.Figure:
    """Change over time: one line in the accent color, the latest value labeled."""
    data = df.sort_values(date)
    d3 = _D3[_kind(kind, data[value].abs().max())]
    unit = _SUFFIX.get(kind, "")
    fig = px.line(data, x=date, y=value)
    fig.update_traces(
        line={"color": ACCENT, "width": 3},
        hovertemplate=f"%{{x}}: %{{y:{d3}}}{unit}<extra></extra>",
    )
    last = data.iloc[-1]
    fig.add_annotation(
        x=last[date], y=last[value], text=fmt(last[value], kind),
        showarrow=False, xanchor="left", xshift=8, font={"color": ACCENT, "size": 14},
    )
    fig.update_xaxes(title=None, showgrid=False)
    fig.update_yaxes(title=None, tickformat=d3, gridcolor="#ECEEF1")
    return _house(fig, height=320)


def narrow_margins() -> None:
    """Narrower side margins, for a screen whose table needs the width."""
    st.html("<style>.stMainBlockContainer {padding-left: 2rem; padding-right: 2rem}</style>")


def highlight_table(df: pd.DataFrame, rows: list[int], cells: list[tuple[int, str]],
                    widths: dict[str, int]) -> None:
    """A table of exact values with some of it picked out.

    rows (positions) are the subject's own: filled with the accent color.
    cells (row position, column) are shaded in the light accent, also inside
    a filled row. widths are in pixels. Every row shows, without scrolling.
    """
    def styles(data: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame("", index=data.index, columns=data.columns)
        for row in rows:
            out.iloc[row] = f"background-color: {ACCENT}; color: white"
        for row, column in cells:
            out.loc[data.index[row], column] = f"background-color: {ACCENT_TINT}; color: {TEXT}"
        return out

    st.dataframe(df.style.apply(styles, axis=None), hide_index=True, width="stretch",
                 height=35 * (len(df) + 1) + 3,
                 column_config={name: st.column_config.Column(width=w) for name, w in widths.items()})


def show(fig: go.Figure) -> None:
    """Put a chart on the page, full width, without the toolbar."""
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def nothing_to_show(what: str = "these filters") -> None:
    """The note shown when a filter leaves no rows."""
    st.info(f"No data for {what}. Widen the filters to see results.")


def _house(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 0, "r": 60, "t": 10, "b": 0},
        plot_bgcolor="white",
        paper_bgcolor="white",
        font={"color": TEXT, "size": 14},
        showlegend=False,
    )
    return fig
