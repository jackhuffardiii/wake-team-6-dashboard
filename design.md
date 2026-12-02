# Design

How the dashboard looks: each screen as drawn, and the style rules every
chart follows. `/dashkit:design` draws the screens from `spec.md` and builds
`mockup.py`; `/dashkit:review-dashboard` checks the finished app against this
file. The rules live in code in `dashboard/charts.py` and
`.streamlit/config.toml`; change a rule here and there together. Once the
dashboard is finished, the team makes the look its own in Make it yours
(`/dashkit:make-it-yours`).

---

## Screens

Agreed with Mariana Pestana (Design Lead) on 2 December 2026, driven by Simon
Malone. Groups everywhere: Haas, close rivals (positions 5 to 8 except Haas),
midfield (everyone outside the top four except Haas), top four.

| # | Framed question | Chart | Why | Tiles on that screen |
|---|---|---|---|---|
| 1 | How Haas compares with the close rivals, midfield and top four on one-lap speed, race pace and finishing | Two ranked bar charts side by side, Q1 gap and fastest race lap gap (four groups, Haas highlighted), then a table of average qualifying position, average finishing position, places gained and finishing rate | The spec puts the Q1 and race lap gaps side by side; the other four are values Elena will look up | Screen 1: points per start (vs close rivals) · starting position cost · Q1 gap (vs close rivals) · standings position and points (vs 6th place) |
| 2 | Which gap costs Haas the most, and how wide the front is | Bars from a zero line: starting position, race pace and everything else, finishing; one chart against the close rivals, one against the midfield. The top-four gap, the range note and the front-to-close-rivals line sit beside it as text | Shows which part to fix first in five seconds; costs run right of zero, gains left | (screen 1 tiles) |
| 3 | Share of entries ending in a mechanical failure | Percent bars, four groups, Haas highlighted; incident rate in a small table beneath | Shares compared across groups | Screen 2: mechanical failure rate (vs close rivals) · points lost per entry (vs close rivals) · incident rate (vs close rivals) |
| 4 | Points lost to mechanical failures per entry | Ranked bars, four groups, Haas highlighted, labelled an estimate | Items ranked by size | (screen 2 tiles) |
| 5 | Median pit-stop gap, race by race | A line of the per-race gap to the close rivals, rounds 1 to 12 | Change over time; the season means against all three groups are the tiles | Screen 3: per-stop gap vs close rivals · vs midfield · vs top four · stops per classified car (vs close rivals) |
| 6 | Pit-lane time per race and stops per car | Ranked bars of stops per classified car, four groups; a table of the per-race pit-lane time gap against each group | The per-race gap swings with strategy, so a table shows it without a misleading trend | (screen 3 tiles) |
| 7 | Which teams climbed from 7th or lower to 5th or higher | A table of the twelve climbs: team, seasons, position from and to | Exact values to look up | Screen 4: climbs found · climbs where Q1 gap changed most · Haas's own climb, Q1 rank from and to |
| 8 | What changed most, and what improved first | Ranked bars counting the climbs where each cause changed most (ties count for each tied cause), then a table of each climb's rank changes with the middle-year column | The count gives the pattern in five seconds; the table keeps every climb | (screen 4 tiles) |

---

## Make it yours

<What your team made its own, and why, in a few sentences, in your own words. Written at the end of /dashkit:make-it-yours.>

---

## Style rules

These are the house style. Until Make it yours, change a rule only for a
reason the stakeholder gives; in Make it yours the look is the team's to
change, with this file updated in the same commit.

### Page

- Each screen opens with one sentence stating the main takeaway, then a row
  of three or four headline numbers (`charts.kpi_row`), each shown against a
  comparison: last year, a target, or the average.
- Then one section per framed question, in the order the stakeholder's
  decision needs them.
- Filters sit in the sidebar and apply to the whole screen. Their defaults
  show the most recent complete period.
- The cover page, where the app opens, is the exception to the rules above:
  it shows the database's name and the stakeholder brief, word for word, and
  needs no takeaway, headline numbers, or filters. How it looks is the
  team's, from Make it yours.

### Choosing a chart

| The question compares | Chart | Helper |
|---|---|---|
| Items ranked by size | Horizontal bars, largest at the top | `charts.ranked_bar` |
| Change over time | A line | `charts.trend_line` |
| Shares of a whole (up to five parts) | Horizontal bars of percentages, not a pie | `charts.ranked_bar(kind="percent")` |
| Exact values someone will look up | A table | `st.dataframe` |
| Parts of a gap, some of them negative | Horizontal bars from a zero line: costs right, gains left; the largest cost in the accent | `charts.split_bar` |
| How often each item was the answer, across cases | Horizontal bars of counts, largest at the top | `charts.ranked_bar(kind="count")` |

Anything else (a distribution, two measures against each other): agree on
the chart with the team before building it, and add a row here.

### Words

- Every section's headline states its takeaway with the number, computed
  from the data: "The South earns 35% of sales", not "Sales by region"
  (`charts.headline`).
- Under the headline, one caption: the metric, its period, and its filters,
  as `spec.md` defines them.
- Labels in plain words, never column names: "Revenue", not
  `total_revenue`. Sentence case.

### Numbers

- Money in whole dollars ($1,234), with cents under $10 ($5.65); counts
  with separators (1,234); percentages to one decimal (12.3%).
- Bars start at zero.

### Color

- One accent color for what the headline is about; neutral gray for
  everything else; red only for a loss or a miss.
- A category keeps the same color on every chart.
- Color never carries a meaning alone: the headline or a label says it too.
- Nothing decorative: no 3-D, no background images, gridlines only where
  reading a value needs them.

### When there is nothing to show

- A filter that leaves no rows shows a short note (`charts.nothing_to_show`)
  in place of an error or an empty chart.
