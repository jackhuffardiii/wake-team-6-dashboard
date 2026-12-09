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

import base64
import textwrap
from itertools import accumulate

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# The team's livery (design.md, "Color and type"; Make it yours): a carbon-
# black car with Haas red and bright white. Haas is always Haas red, the
# accent; the other groups are gray; purple marks the best group, like a
# fastest sector. Red no longer marks a loss. Red and purple fill bars,
# arrows and chips only: every label is drawn in TEXT or TEXT_DIM, so text
# keeps a contrast of at least 4.5 to 1 on BACKGROUND and PANEL
# (tests/test_livery.py checks it). These match .streamlit/config.toml.
ACCENT = "#E6002D"  # Haas red
NEUTRAL = "#73737F"
PURPLE = "#C77DFF"
ACCENT_TINT = "#5A0716"  # a dark Haas red, for Haas's row in a table
CELL_TINT = "#2C2C33"  # a lighter carbon gray, for picking out single table cells
YELLOW = "#FFD12E"  # a slower sector on the F1 timing screen: Haas slower that race (red marks Haas, never a loss)
LAMP = "#FF1E1E"  # the starting lights: decoration only, never data (design.md, Make it yours)
BACKGROUND = "#07070A"  # carbon black
PANEL = "#131317"  # a carbon panel
TEXT = "#FFFFFF"  # bright white
TEXT_DIM = "#A7A7B2"
FONT = "Titillium Web, sans-serif"

# Livery chips: our own picks from each team's 2026 colors (spec Q9), keyed
# on today's constructor_id, so a renamed team shows its colors today.
LIVERY = {"alpine": "#FF87BC", "aston-martin": "#229971", "audi": "#B8B8C0",
          "cadillac": "#C9A227", "ferrari": "#A6051A", "haas": ACCENT,
          "mclaren": "#FF8000", "mercedes": "#00D2BE", "racing-bulls": "#6692FF",
          "red-bull": "#3671C6", "williams": "#64C4FF"}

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
    best: str | None = None,
) -> go.Figure:
    """Items ranked by size: horizontal bars, largest at the top.

    The highlighted item (the largest, unless named) gets the accent color;
    the rest stay neutral; `best` names an item drawn in purple, like a
    fastest sector. Each bar carries its value, so the chart needs no
    axis numbers or gridlines.
    """
    data = df.nlargest(top, value)
    focus = highlight if highlight is not None else data.iloc[0][label]
    colors = [ACCENT if item == focus else PURPLE if item == best else NEUTRAL for item in data[label]]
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
    # automargin: long names such as "Midfield (28 of 144)" get room instead of being cut off
    fig.update_yaxes(categoryorder="total ascending", title=None, automargin=True)
    fig.update_xaxes(visible=False, rangemode="tozero")
    return _house(fig, height=max(240, 34 * len(data) + 60))


def split_bar(df: pd.DataFrame, label: str, value: str, kind: str = "points",
              highlight: str | None = None) -> go.Figure:
    """Parts of a gap, some of them negative: bars from a zero line.

    Costs run right of zero, gains left, largest cost on top. The largest
    cost (or the `highlight` item; "" for none, when no bar is Haas) gets the
    accent color; the rest stay neutral. Each bar
    carries its value, and a thin line marks zero.
    """
    data = df.sort_values(value, ascending=False)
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
    fig.update_yaxes(categoryorder="array", categoryarray=list(data[label])[::-1], title=None)
    # Room at both ends: a gain's value is written left of its bar, where the
    # category names sit, and a cost's value right of its bar.
    low, high = min(0, data[value].min()), max(0, data[value].max())
    pad = 0.6 * ((high - low) or 1)
    fig.update_xaxes(visible=False, range=[low - pad, high + pad])
    fig.update_yaxes(automargin=True)
    fig.add_vline(x=0, line_color=TEXT, line_width=1)
    return _house(fig, height=max(200, 34 * len(data) + 60))


def waterfall(df: pd.DataFrame, label: str, value: str, total_label: str, kind: str = "points",
              display: dict[str, str] | None = None) -> go.Figure:
    """Parts of a gap that add up to it: a waterfall from zero to the total.

    Costs first, largest on top, then gains; each part floats from where the
    one above ended, a dashed line carries the running total down, and the
    total sits at the bottom as an outlined bar. The largest cost gets the
    accent color. The parts are the first trace and the total the second, so
    the parts can be read back on their own. `display` swaps a part's name
    on screen (say "Starting position" for "One-lap speed") without renaming it.
    """
    data = df.sort_values(value, ascending=False)
    names, values = list(data[label]), [float(v) for v in data[value]]
    ends = list(accumulate(values))
    bases = [0.0] + ends[:-1]
    total = ends[-1]
    d3 = _D3[_kind(kind, max(abs(v) for v in values + [total]))]
    unit = _SUFFIX.get(kind, "")
    colors = [ACCENT if i == 0 and v > 0 else NEUTRAL for i, v in enumerate(values)]
    fig = go.Figure([
        go.Bar(y=names, x=values, base=bases, orientation="h", marker_color=colors,
               texttemplate=f"%{{x:+{d3}}}{unit}", textposition="outside", cliponaxis=False,
               hovertemplate=f"%{{y}}: %{{x:+{d3}}}{unit}<extra></extra>"),
        go.Bar(y=[total_label], x=[total], orientation="h",
               marker={"color": PANEL, "line": {"color": TEXT, "width": 1.5}},
               texttemplate=f"%{{x:{d3}}}{unit}", textposition="outside", cliponaxis=False,
               hovertemplate=f"%{{y}}: %{{x:{d3}}}{unit}<extra></extra>"),
    ])
    rows = names + [total_label]  # top to bottom
    order = rows[::-1]  # Plotly lists categories bottom to top
    shown = {**{r: r for r in rows}, **(display or {})}
    fig.update_yaxes(categoryorder="array", categoryarray=order, tickvals=order,
                     ticktext=[shown[r] for r in order], title=None, automargin=True)
    for i, end in enumerate(ends):  # the running total, carried down to the next row
        top, below = len(rows) - 1 - i, len(rows) - 2 - i
        fig.add_shape(type="line", x0=end, x1=end, y0=top - 0.4, y1=below + 0.4,
                      line={"color": TEXT_DIM, "width": 1, "dash": "dot"})
    low, high = min(0, *ends), max(0, *ends)
    pad = 0.6 * ((high - low) or 1)
    fig.update_xaxes(visible=False, range=[low - pad, high + pad])
    fig.add_vline(x=0, line_color=TEXT, line_width=1)
    return _house(fig, height=max(200, 34 * len(rows) + 60))


def _ticks(axis_range: list[float], values: list[float]) -> list[float] | None:
    """Round tick marks across `axis_range`, none below zero when every value is
    zero or more (a padded axis must not show "-0.20 points lost")."""
    import math
    lo, hi = axis_range
    rough = (hi - lo) / 5
    step = 10 ** math.floor(math.log10(rough))
    step *= next(m for m in (1, 2, 2.5, 5, 10) if rough <= m * step)
    first = math.ceil(lo / step) * step
    ticks = [round(first + i * step, 10) for i in range(int((hi - first) / step) + 1)]
    return [t for t in ticks if t >= 0] if min(values) >= 0 else ticks


def quadrant(df: pd.DataFrame, label: str, x: str, y: str, x_title: str, y_title: str,
             reference: str, corners: dict[str, str], x_kind: str = "points", y_kind: str = "points",
             highlight: str = "Haas") -> go.Figure:
    """Two measures at once: one labelled dot per item, a 2x2 split.

    Dashed lines cross at the `reference` item (the close rivals), so each
    other dot sits in a corner that says, in words, how it compares; `corners`
    gives those words for "top_left", "top_right", "bottom_left" and
    "bottom_right". The highlighted item is Haas red, the rest gray. Each
    dot's name is its text, written above it.
    """
    names = list(df[label])
    xs, ys = [float(v) for v in df[x]], [float(v) for v in df[y]]
    dx, dy = _D3[x_kind], _D3[y_kind]
    ux, uy = _SUFFIX.get(x_kind, ""), _SUFFIX.get(y_kind, "")
    fig = go.Figure(go.Scatter(
        x=xs, y=ys, text=names, mode="markers+text", textposition="top center",
        marker={"color": [ACCENT if n == highlight else NEUTRAL for n in names], "size": 16,
                "line": {"color": BACKGROUND, "width": 2}},
        textfont={"color": TEXT, "size": 13}, cliponaxis=False,
        hovertemplate=f"%{{text}}: %{{x:{dx}}}{ux}, %{{y:{dy}}}{uy}<extra></extra>",
    ))

    def span(values, low_pad, high_pad):
        lo, hi = min(values), max(values)
        room = (hi - lo) or 1
        return [lo - low_pad * room, hi + high_pad * room]

    # Room above and below the dots, so the corner words never sit on a dot
    x_range, y_range = span(xs, 0.2, 0.2), span(ys, 0.35, 0.35)
    rx, ry = xs[names.index(reference)], ys[names.index(reference)]
    dash = {"color": TEXT_DIM, "width": 1, "dash": "dash"}
    fig.add_shape(type="line", x0=rx, x1=rx, y0=y_range[0], y1=y_range[1], line=dash, layer="below")
    fig.add_shape(type="line", x0=x_range[0], x1=x_range[1], y0=ry, y1=ry, line=dash, layer="below")
    spots = {"top_left": (0, 1, "left", "top"), "top_right": (1, 1, "right", "top"),
             "bottom_left": (0, 0, "left", "bottom"), "bottom_right": (1, 0, "right", "bottom")}
    for corner, text in corners.items():
        px_, py_, xa, ya = spots[corner]
        # Two lines ("Breaks down more,<br>costs less"), so the two corners of
        # one edge never run into each other in a narrow window or on a phone.
        fig.add_annotation(x=px_, y=py_, xref="paper", yref="paper", text=text.replace(", ", ",<br>", 1),
                           showarrow=False, xanchor=xa, yanchor=ya, align="left" if xa == "left" else "right",
                           font={"color": TEXT_DIM, "size": 12})
    fig.update_xaxes(title=x_title, range=x_range, tickformat=dx, ticksuffix=ux, gridcolor=PANEL,
                     zeroline=False, tickfont={"color": TEXT_DIM}, tickvals=_ticks(x_range, xs))
    fig.update_yaxes(title=y_title, range=y_range, tickformat=dy, ticksuffix=uy, gridcolor=PANEL,
                     zeroline=False, tickfont={"color": TEXT_DIM}, automargin=True, tickvals=_ticks(y_range, ys))
    fig = _house(fig, height=400)
    fig.update_layout(margin={"l": 10, "r": 20, "t": 10, "b": 10})
    return fig


def stopwatch(df: pd.DataFrame, label: str, value: str, kind: str = "seconds",
              highlight: str = "Haas") -> go.Figure:
    """Times that differ by little: one dot per item on its own lane, on an
    axis zoomed in on the times (it does not start at zero), quickest on top.

    The highlighted item is Haas red, the quickest purple, like a fastest
    sector; each dot carries its time.
    """
    data = df.sort_values(value)
    names, values = list(data[label]), [float(v) for v in data[value]]
    d3, unit = _D3[_kind(kind, max(values))], _SUFFIX.get(kind, "")
    colors = [ACCENT if n == highlight else PURPLE if i == 0 else NEUTRAL for i, n in enumerate(names)]
    fig = go.Figure(go.Scatter(
        x=values, y=names, mode="markers+text", texttemplate=f"%{{x:{d3}}}{unit}",
        textposition="middle right", textfont={"color": TEXT, "size": 13}, cliponaxis=False,
        marker={"color": colors, "size": 18, "line": {"color": BACKGROUND, "width": 2}},
        hovertemplate=f"%{{y}}: %{{x:{d3}}}{unit}<extra></extra>",
    ))
    lo, hi = min(values), max(values)
    room = (hi - lo) or 1
    x_range = [lo - 0.25 * room, hi + 0.35 * room]
    for name in names:  # a lane for each item, like the pit lane itself
        fig.add_shape(type="line", x0=x_range[0], x1=x_range[1], y0=name, y1=name,
                      line={"color": PANEL, "width": 10}, layer="below")
    fig.update_xaxes(range=x_range, tickformat=d3, ticksuffix=unit, side="top", gridcolor=PANEL,
                     zeroline=False, tickfont={"color": TEXT_DIM})
    fig.update_yaxes(categoryorder="array", categoryarray=names[::-1], title=None, automargin=True)
    return _house(fig, height=max(220, 48 * len(names) + 70))


def sector_squares(df: pd.DataFrame, row: str, col: str, value: str, kind: str = "seconds",
                   rows: list[str] | None = None) -> go.Figure:
    """Race by race at a glance, like the sector colours on the F1 timing
    screen: one square per row and race, F1 yellow where Haas was slower
    (the value is above zero), purple where it was faster, gray where there
    is no value. The value shows on hover; each row's name, with its count
    of slower races, sits above the row.
    """
    rows = rows or list(dict.fromkeys(df[row]))
    cols = sorted(int(c) for c in df[col].unique())
    wide = df.pivot(index=row, columns=col, values=value).reindex(index=rows, columns=cols)
    z = [[(1 if v > 0 else -1) if pd.notna(v) else 0 for v in r] for r in wide.values]
    custom = [[float(v) if pd.notna(v) else None for v in r] for r in wide.values]
    d3, unit = _D3[kind], _SUFFIX.get(kind, "")
    fig = go.Figure(go.Heatmap(
        x=cols, y=rows, z=z, customdata=custom, zmin=-1, zmax=1, showscale=False, xgap=3,
        colorscale=[[0.0, PURPLE], [0.5, CELL_TINT], [1.0, YELLOW]],
        hovertemplate=f"%{{y}}, round %{{x}}: %{{customdata:+{d3}}}{unit}<extra></extra>",
    ))
    # Each row's name and its count of slower races sit above the row, not
    # beside it, so the squares get the full width and the twelve round
    # numbers stay level and readable in a narrow window or on a phone.
    pitch, gap = 80, 28  # pixels per row, and the band above each row's squares for its label
    for name, codes in zip(rows, z):
        slower = sum(c == 1 for c in codes)
        fig.add_annotation(x=cols[0] - 0.5, y=name, xanchor="left", yanchor="bottom", yshift=(pitch - gap) / 2 + 2,
                           text=f"{name} · <span style='color:{TEXT_DIM}'>slower in {slower} of {sum(c != 0 for c in codes)}</span>",
                           showarrow=False, align="left", font={"color": TEXT, "size": 13})
    fig.update_traces(ygap=gap)
    fig.update_xaxes(tickvals=cols, ticktext=[str(c) for c in cols], side="bottom", showgrid=False, title=None,
                     tickangle=0, zeroline=False, tickfont={"color": TEXT_DIM, "size": 11},
                     range=[cols[0] - 0.5, cols[-1] + 0.5])
    fig.update_yaxes(categoryorder="array", categoryarray=rows[::-1], title=None, showticklabels=False,
                     showgrid=False, zeroline=False)
    fig = _house(fig, height=pitch * len(rows) + 30)
    fig.update_layout(margin={"l": 0, "r": 0, "t": gap - 4, "b": 22})
    return fig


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
    fig.update_yaxes(title=None, tickformat=d3, gridcolor=PANEL)
    return _house(fig, height=320)


def narrow_margins() -> None:
    """Narrower side margins, for a screen whose table needs the width."""
    st.html("<style>.stMainBlockContainer {padding-left: 2rem; padding-right: 2rem}</style>")


def highlight_table(df: pd.DataFrame, rows: list[int], cells: list[tuple[int, str]],
                    widths: dict[str, int], pinned: tuple[str, ...] = ()) -> None:
    """A table of exact values with some of it picked out.

    rows (positions) are the subject's own: filled with dark Haas red, which
    keeps the text above 4.5 to 1. cells (row position, column) are shaded
    in a lighter gray, also inside a filled row. widths are in pixels. Every row shows, without scrolling.
    pinned columns stay on the left while a table wider than the screen scrolls sideways.
    """
    def styles(data: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame("", index=data.index, columns=data.columns)
        for row in rows:
            out.iloc[row] = f"background-color: {ACCENT_TINT}; color: {TEXT}"
        for row, column in cells:
            out.loc[data.index[row], column] = f"background-color: {CELL_TINT}; color: {TEXT}"
        return out

    st.dataframe(df.style.apply(styles, axis=None), hide_index=True, width="stretch",
                 height=35 * (len(df) + 1) + 3,
                 column_config={name: st.column_config.Column(width=w, pinned=name in pinned)
                                for name, w in widths.items()})


def timing_tower(df: pd.DataFrame, highlight: str = "Haas") -> None:
    """Exact values someone will look up, styled like the broadcast timing
    tower: one row per item, the subject's row (first column equal to
    `highlight`) shaded in dark Haas red. Every row shows, without scrolling.
    """
    def styles(row: pd.Series) -> list[str]:
        shade = f"background-color: {ACCENT_TINT}; color: {TEXT}" if row.iloc[0] == highlight else ""
        return [shade] * len(row)

    st.dataframe(df.style.apply(styles, axis=1), hide_index=True, width="stretch",
                 height=35 * (len(df) + 1) + 3)


def checkered_strip(where=st) -> None:
    """The livery band at the top of a screen (or the sidebar): a Haas red
    flash cut on the diagonal, two white pinstripes, then the checkered flag
    (design.md, Make it yours). Decoration only, never data."""
    flag = f"repeating-conic-gradient({TEXT} 0 25%, {BACKGROUND} 0 50%) 0 0/7px 7px"
    where.html(
        '<div style="display:flex;align-items:stretch;gap:5px;height:14px;margin:0 0 0.6rem 0">'
        f'<div style="flex:0 0 58%;background:linear-gradient(90deg,{ACCENT_TINT},{ACCENT} 35%);'
        'clip-path:polygon(0 0,100% 0,calc(100% - 14px) 100%,0 100%)"></div>'
        f'<div style="flex:0 0 5px;margin-left:-12px;background:{TEXT};transform:skewX(-45deg)"></div>'
        f'<div style="flex:0 0 3px;background:{TEXT};opacity:0.55;transform:skewX(-45deg)"></div>'
        f'<div style="flex:1;margin-left:6px;background:{flag};opacity:0.9;'
        '-webkit-mask-image:linear-gradient(90deg,transparent,#000 35%);mask-image:linear-gradient(90deg,transparent,#000 35%)"></div>'
        '</div>'
    )


def livery() -> None:
    """The team's livery across every screen (design.md, Make it yours): a
    carbon-black page with a faint carbon weave, white headlines set in heavy
    italic with a red flash before them, number tiles as carbon panels with a
    red top edge and a cut corner, a black sidebar edged in red, and red
    parallelogram buttons. Text stays TEXT or TEXT_DIM; red only fills."""
    weave = ("repeating-linear-gradient(45deg,rgba(255,255,255,0.018) 0 2px,transparent 2px 6px),"
             "repeating-linear-gradient(-45deg,rgba(255,255,255,0.018) 0 2px,transparent 2px 6px)")
    cut = "polygon(0 0,calc(100% - 16px) 0,100% 16px,100% 100%,0 100%)"
    st.html(f"""<style>
[data-testid="stApp"]{{background:radial-gradient(1200px 420px at 100% 0,rgba(230,0,45,0.10),transparent 70%),{weave},{BACKGROUND}}}
[data-testid="stHeader"]{{background:transparent}}
[data-testid="stSidebar"]{{background:#000;border-right:2px solid {ACCENT}}}
[data-testid="stSidebarNav"] a{{border-radius:0;border-left:3px solid transparent}}
[data-testid="stSidebarNav"] a[aria-current="page"]{{border-left-color:{ACCENT};background:{PANEL}}}
[data-testid="stSidebarNav"] a span{{letter-spacing:0.04em}}
h1,h2,h3{{font-family:{FONT};font-style:italic;font-weight:900 !important;color:{TEXT} !important;letter-spacing:0.01em}}
.stMain h2,.stMain h3{{position:relative;padding-left:1.15rem !important}}
.stMain h2::before,.stMain h3::before{{content:"";position:absolute;left:0;top:0.25em;bottom:0.25em;width:0.45rem;
  background:linear-gradient({ACCENT},{ACCENT}) left/60% 100% no-repeat,linear-gradient({TEXT},{TEXT}) right/18% 100% no-repeat;
  transform:skewX(-18deg)}}
[data-testid="stCaptionContainer"]{{color:{TEXT_DIM} !important;letter-spacing:0.02em}}
[data-testid="stMetric"]{{background:linear-gradient(160deg,{PANEL},{BACKGROUND});border:1px solid {CELL_TINT};
  border-top:3px solid {ACCENT};padding:0.7rem 1rem 0.6rem;clip-path:{cut}}}
[data-testid="stMetricLabel"] p{{text-transform:uppercase;letter-spacing:0.14em;font-size:0.74rem !important;
  font-weight:700;color:{TEXT_DIM} !important}}
[data-testid="stMetricValue"]{{font-family:{FONT};font-style:italic;font-weight:900;color:{TEXT}}}
.stButton button,.stPageLink a{{border-radius:0 !important;clip-path:polygon(10px 0,100% 0,calc(100% - 10px) 100%,0 100%);
  text-transform:uppercase;letter-spacing:0.05em;font-weight:700;white-space:nowrap}}
.stButton button[kind="secondary"]{{background:{PANEL};border:1px solid {TEXT_DIM}}}
.stButton button[kind="primary"]{{background:{ACCENT};border:none;color:{TEXT}}}
.stPageLink a{{background:{PANEL};border-bottom:2px solid {ACCENT}}}
[data-testid="stExpander"] details{{border-radius:0;border:1px solid {CELL_TINT};border-left:3px solid {TEXT};background:{PANEL}}}
[data-testid="stExpander"] summary p{{text-transform:uppercase;letter-spacing:0.08em;font-weight:700}}
[data-testid="stDataFrame"]{{border-top:2px solid {ACCENT}}}
[data-testid="stAlert"]{{border-radius:0;border-left:3px solid {ACCENT}}}
::-webkit-scrollbar{{width:8px;height:8px}}::-webkit-scrollbar-track{{background:#000}}
::-webkit-scrollbar-thumb{{background:{CELL_TINT}}}::-webkit-scrollbar-thumb:hover{{background:{ACCENT}}}
</style>""")


def climb_arrows(df: pd.DataFrame) -> go.Figure:
    """Where teams moved from and to: one row per climb, an arrow from start
    position to finish position (design.md, "Choosing a chart").

    df: one row per climb with `label` ("Haas 2017 to 2018"), `team_id`
    (today's constructor, for its livery chip), `from_position`,
    `to_position`, `cause` (the cause that changed most, in words) and
    `highlight` (True for the climb drawn in the accent). Each climb is its
    own trace, named by its label; its cause is written at the end of its row.
    """
    fig = go.Figure()
    for row in df.itertuples():
        color = ACCENT if row.highlight else NEUTRAL
        fig.add_trace(go.Scatter(
            x=[row.from_position, row.to_position], y=[row.label, row.label], name=row.label,
            mode="lines+markers", line={"color": color, "width": 4},
            marker={"color": color, "size": [9, 16], "symbol": ["circle", "arrow"], "angleref": "previous"},
            hovertemplate=f"{row.label}: {ordinal(row.from_position)} to {ordinal(row.to_position)}<extra></extra>",
        ))
        # The cause sits under its own arrow, so the chart needs no room for
        # text past 4th and nothing runs off the edge in a narrow window.
        fig.add_annotation(x=(row.from_position + row.to_position) / 2, y=row.label, text=row.cause,
                           showarrow=False, xanchor="center", yanchor="top", yshift=-6,
                           font={"color": TEXT_DIM, "size": 12})
    low = max(df["from_position"])
    fig.add_trace(go.Scatter(  # the livery chips, at the left of each row
        x=[low + 0.6] * len(df), y=list(df["label"]), name="livery", mode="markers", hoverinfo="skip",
        marker={"symbol": "square", "size": 12, "color": [LIVERY.get(t, NEUTRAL) for t in df["team_id"]]},
    ))
    ticks = list(range(int(low), 3, -1))
    fig.update_xaxes(range=[low + 0.9, 3.5], tickvals=ticks, ticktext=[ordinal(p) for p in ticks],
                     side="top", showgrid=True, gridcolor=PANEL, zeroline=False, tickfont={"color": TEXT_DIM})
    fig.update_yaxes(categoryorder="array", categoryarray=list(df["label"])[::-1], title=None)
    fig = _house(fig, height=58 * len(df) + 60)
    fig.update_layout(margin={"l": 0, "r": 10, "t": 30, "b": 0})
    return fig


def _car(color: str) -> str:
    """A top-down F1 car, nose up, as an SVG data URI: front wing, nose,
    sidepods, halo, rear wing and four wheels. Our own drawing, no team's."""
    wheel, dark = "#000000", BACKGROUND
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 100">'
        f'<g fill="{wheel}" stroke="{TEXT_DIM}" stroke-width="0.6">'
        '<rect x="1.5" y="18" width="8" height="15" rx="2"/><rect x="30.5" y="18" width="8" height="15" rx="2"/>'
        '<rect x="0.5" y="68" width="9" height="18" rx="2"/><rect x="30.5" y="68" width="9" height="18" rx="2"/></g>'
        f'<g fill="{color}">'
        '<rect x="3" y="4" width="34" height="5" rx="1"/>'
        '<path d="M17 7 L23 7 L24.5 40 L15.5 40 Z"/>'
        '<path d="M12 38 L28 38 L32 58 L29 86 L11 86 L8 58 Z"/>'
        '<rect x="5" y="88" width="30" height="7" rx="1"/></g>'
        f'<ellipse cx="20" cy="50" rx="3.6" ry="7" fill="{dark}"/>'
        '</svg>'
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def _lights() -> str:
    """The five starting lights, lit, as an SVG data URI (decoration; design.md, Make it yours)."""
    lamps = "".join(f'<circle cx="{20 + 40 * i}" cy="20" r="12" fill="{LAMP}"/>' for i in range(5))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 40">'
           f'<rect x="1" y="2" width="198" height="36" rx="8" fill="#000000" stroke="{TEXT_DIM}"/>{lamps}</svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def _start_line() -> str:
    """A checkered start line, two rows of squares, as an SVG data URI (decoration)."""
    cols = 160
    squares = "".join(f'<rect x="{c}" y="{r}" width="1" height="1" fill="#FFFFFF"/>'
                      for r in range(2) for c in range(cols) if (c + r) % 2 == 0)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cols} 2" preserveAspectRatio="none">{squares}</svg>'
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def starting_grid(teams: pd.DataFrame, slot_points: dict[int, float],
                  sections: list[tuple[str, int]] = (), slots: int = 22) -> go.Figure:
    """The starting grid as cars (design.md, "Choosing a chart"), under the
    five starting lights and a checkered start line.

    teams: the 2026 teams ranked by average qualifying position (`constructor_id`,
    `name`), best first; each takes two slots in turn and its cars are drawn in
    its livery. Every slot shows its number at the car's nose, then its team
    and `slot_points`, the points a start from it is worth (a dash for a slot
    nobody started from), in an annotation named for the slot ("P5"). Odd
    slots on the left, a little ahead, each car behind a painted grid-box line.
    sections: (label, last slot) for each run of teams, top first; each is
    labelled between the columns, and a dotted line, stepped to follow the
    staggered grid, runs through the gap after every section but the last.
    """
    def spot(slot: int) -> tuple[float, float]:
        return (slot - 1) % 2, (slot - 1) // 2 + (0.45 if slot % 2 == 0 else 0)

    fig = go.Figure()
    # Lights centered between the two columns of cars, over a checkered start line.
    fig.add_layout_image(source=_lights(), xref="x", yref="y", x=0.2, y=-1.2, sizex=0.5, sizey=0.36,
                         xanchor="center", yanchor="middle", sizing="contain")
    fig.add_layout_image(source=_start_line(), xref="x", yref="y", x=-0.45, y=-0.8, sizex=1.9, sizey=0.12,
                         xanchor="left", yanchor="middle", sizing="stretch", layer="below")
    first = 1
    for i, (label, last) in enumerate(sections):
        top, bottom = spot(first)[1], spot(last)[1]
        # Between the left column's labels and the right column's cars, and between two rows.
        # x=0.26 keeps the label clear of the right column's slot numbers on a phone.
        fig.add_annotation(x=0.26, y=int((top + bottom) / 2) + 0.34, text="<br>".join(textwrap.wrap(label, 12)), name=f"section {label}",
                           showarrow=False, xanchor="center", font={"color": TEXT, "size": 13})
        if i < len(sections) - 1:
            # Cars span 0.4 either side of their slot and their grid box sits
            # 0.48 ahead, so each line runs through the gap between two cars.
            row = last // 2
            left, right = row - 0.55, row - 0.09
            fig.add_shape(type="path", path=f"M -0.48 {left} L 0.5 {left} L 0.55 {right} L 1.48 {right}",
                          line={"color": TEXT_DIM, "width": 2, "dash": "dot"}, layer="below")
        first = last + 1
    for slot in range(1, slots + 1):
        x, y = spot(slot)
        team = teams.iloc[(slot - 1) // 2] if (slot - 1) // 2 < len(teams) else None
        color = LIVERY.get(team["constructor_id"], NEUTRAL) if team is not None else CELL_TINT
        fig.add_shape(type="line", x0=x - 0.38, x1=x - 0.22, y0=y - 0.48, y1=y - 0.48,
                      line={"color": TEXT_DIM, "width": 2}, layer="below")  # the painted grid box
        fig.add_layout_image(source=_car(color), xref="x", yref="y", x=x - 0.3, y=y,
                             sizex=0.24, sizey=0.8, xanchor="center", yanchor="middle", sizing="contain")
        fig.add_annotation(x=x - 0.36, y=y - 0.28, text=f"<b>P{slot}</b>", showarrow=False,
                           xanchor="right", font={"color": TEXT, "size": 13})
        worth = f"{slot_points[slot]:.2f} pts" if slot in slot_points else "—"
        name = team["name"] if team is not None else "No team"
        fig.add_annotation(x=x - 0.22, y=y - 0.16, text=f"{name} · {worth}", name=f"P{slot}",
                           showarrow=False, xanchor="left", font={"color": TEXT_DIM, "size": 12})
    fig.update_xaxes(visible=False, range=[-0.62, 1.5])  # room left of the cars for "P11"
    fig.update_yaxes(visible=False, range=[(slots - 1) // 2 + 1, -1.5])
    return _house(fig, height=80 * ((slots + 1) // 2) + 120)


def show(fig: go.Figure) -> None:
    """Put a chart on the page, full width, without the toolbar."""
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def nothing_to_show(what: str = "these filters") -> None:
    """The note shown when a filter leaves no rows."""
    st.info(f"No data for {what}. Widen the filters to see results.")


def curve_note(rounds: int) -> None:
    """The note that replaces a figure built on the 2026 grid-slot curve before round 5 (AC-33)."""
    st.info(f"The points split needs at least five rounds of 2026 results; through round {rounds} each "
            "grid slot has too few starts to say what it is worth. Move the slider to round 5 or later.")


def _house(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 0, "r": 60, "t": 10, "b": 0},
        plot_bgcolor="rgba(0,0,0,0)",  # the page's own dark background shows through
        paper_bgcolor="rgba(0,0,0,0)",
        font={"color": TEXT, "size": 14, "family": FONT},
        showlegend=False,
        # hover boxes in the livery: carbon black, edged in Haas red, white text
        hoverlabel={"bgcolor": "#000000", "bordercolor": ACCENT, "font": {"color": TEXT, "family": FONT}},
    )
    return fig


# ---------------------------------------------------------------------------
# The cover page (#31, Make it yours; design.md, "The cover page"). Its look is
# the team's: the starting lights, a Haas car at speed, and a timing-screen
# panel for each screen. Red fills the car, the speed lines and the rule only;
# every word is drawn in TEXT or TEXT_DIM.
# ---------------------------------------------------------------------------

def cover_compact() -> None:
    """Less empty space above the cover, so it fits one laptop screen with no scrolling.
    The style goes when the viewer moves to another screen."""
    # In a narrow window each row wraps onto more lines instead of cutting text
    # off: a column never shrinks below the width its words need (the rows are
    # the keyed containers in views/screen_cover.py). At laptop width every
    # column is wider than its minimum, so nothing moves.
    row = '[data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]'
    col = row + ' > [data-testid="stColumn"]'
    st.html("<style>.block-container{padding-top:2.2rem !important;padding-bottom:0.5rem !important}"
            '[data-testid="stMetricValue"]{font-size:1.55rem !important}'
            # the livery tiles, tighter on the cover so the four data tiles share
            # one row beside the sidebar at 1366 px, and labels and notes stay whole
            '[data-testid="stMetric"]{padding:0.45rem 0.5rem 0.4rem !important}'
            '[data-testid="stMetricLabel"] p{letter-spacing:0.04em !important}'
            '[data-testid="stMetricDelta"]{font-size:0.75rem !important}'
            # a long label or note wraps to a second line instead of ending in "..."
            '[data-testid="stMetricLabel"] *,[data-testid="stMetricDelta"] *'
            '{white-space:normal !important;overflow:visible !important;text-overflow:clip !important}'
            f".st-key-cover_numbers > {col} [data-testid=\"stHorizontalBlock\"]{{column-gap:0.6rem !important}}"
            f".st-key-cover_buttons {row}, .st-key-cover_numbers {row}, .st-key-cover_links {row}"
            "{flex-wrap:wrap !important;row-gap:0.4rem}"
            f".st-key-cover_buttons > {col}{{min-width:min(12rem,100%) !important}}"
            f".st-key-cover_numbers > {col}{{min-width:min(24rem,100%) !important}}"
            f".st-key-cover_numbers > {col} {col}{{min-width:min(6rem,100%) !important}}"
            f".st-key-cover_links > {col}{{min-width:min(7.5rem,100%) !important}}"
            f".st-key-cover_links > {col}:nth-child(1){{min-width:min(11rem,100%) !important}}"
            f".st-key-cover_links > {col}:nth-child(2){{min-width:min(10rem,100%) !important}}"
            # the title panel: below 720px wide the car steps aside and the title gets the room
            ".cover-hero{container-type:inline-size}"
            "@container (max-width: 720px){.cover-hero-text{flex:1 1 100% !important}"
            ".cover-hero-car{display:none !important}.cover-hero-title{font-size:2.1rem !important}}"
            "</style>")


def cover_hero(kicker: str, title: str, lede: str) -> None:
    """The cover's opening panel: the question the dashboard answers, in big type,
    beside a Haas car at speed under the starting lights (decoration, no data)."""
    lines = "".join(
        f'<div style="position:absolute;left:{4 + 6 * i}%;top:{34 + 10 * i}%;width:{46 - 8 * i}%;height:3px;'
        f'border-radius:2px;background:linear-gradient(90deg,transparent,{ACCENT});opacity:{0.9 - 0.18 * i}"></div>'
        for i in range(4))
    st.html(f"""
<div class="cover-hero"><div style="display:flex;align-items:stretch;gap:1rem;overflow:hidden;padding:1.5rem 2.2rem 1.5rem 2.8rem;
            position:relative;clip-path:polygon(0 0,calc(100% - 34px) 0,100% 34px,100% 100%,0 100%);
            background:linear-gradient(115deg,{PANEL} 0%,#000 75%);border:1px solid {CELL_TINT};
            border-top:3px solid {ACCENT};font-family:{FONT}">
  <div style="position:absolute;left:0;top:0;bottom:0;width:10px;background:{ACCENT}"></div>
  <div style="position:absolute;left:14px;top:0;bottom:0;width:3px;background:{TEXT}"></div>
  <div class="cover-hero-text" style="flex:0 0 62%">
    <img src="{_lights()}" alt="" style="width:120px;display:block;margin-bottom:0.9rem">
    <div style="font-size:0.78rem;letter-spacing:0.22em;text-transform:uppercase;color:{TEXT_DIM};font-weight:700">{kicker}</div>
    <div class="cover-hero-title" style="font-size:2.6rem;font-weight:900;font-style:italic;text-transform:uppercase;
         letter-spacing:0.01em;line-height:1.02;color:{TEXT};margin:0.5rem 0 0.7rem">{title}</div>
    <div style="font-size:1.02rem;line-height:1.5;color:{TEXT_DIM}">{lede}</div>
  </div>
  <div class="cover-hero-car" style="flex:1;position:relative;min-height:160px">
    {lines}
    <img src="{_car(ACCENT)}" alt="" style="position:absolute;right:14%;top:50%;height:190px;
         transform:translateY(-50%) rotate(90deg)">
  </div>
</div></div>""")


def cover_label(text: str) -> None:
    """A small section label on the cover, with a red rule before it."""
    st.html(f'<div style="display:flex;align-items:center;gap:0.7rem;margin:0.6rem 0 0;font-family:{FONT}">'
            f'<span style="width:28px;height:6px;background:{ACCENT};transform:skewX(-30deg)"></span>'
            f'<span style="font-size:0.8rem;letter-spacing:0.18em;text-transform:uppercase;color:{TEXT};'
            f'font-weight:700">{text}</span></div>')
