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

Numbers in the drawings are the spec's round 12 figures, for scale only.
Within each screen, the section that answers "where does the money go" comes
first; the detail behind it follows.

### Screen 1. Where the points go

```
SIDEBAR                     | Starting position costs Haas 1.41 points per start against its
Through round  [====|] 12   | close rivals, more than the whole 1.18 gap; race pace is ahead.
                            |
                            | [Points per start ] [Starting position] [Q1 gap        ] [Standings      ]
                            | [0.83             ] [cost 1.41        ] [1.25 s         ] [7th, 21 pts    ]
                            | [-1.18 vs close   ] [largest part     ] [+0.30 s vs close] [-42 pts vs 6th ]
                            |
                            | -- Starting position is the gap to fix first ------------------
                            |  Against close rivals (gap 1.18)   Against midfield (gap 0.26)
                            |  Starting position |######## 1.41  Starting position |### 0.51
                            |  Finishing         |# 0.09         Finishing       #|  -0.05
                            |  Race pace + other ##|  -0.32     Race pace + other #|  -0.20
                            |  Note: on 2025-26 and 2022-26 grid curves the cost is 0.98 and
                            |  1.09, and race pace moves to 0.11 and 0.00.
                            |  Top four, for reference: gap 10.34, starting position 10.11.
                            |  The top four score 7.30 times a 5th-to-8th team, the 4th widest
                            |  gap of 21 seasons.
                            |  Standings totals (tie-out): small table, every team
                            |  Framed question 2 · bars from a zero line (split_bar)
                            |
                            | -- Haas is 0.30 s off its close rivals over a lap, 0.61 s in a race
                            |  Q1 gap (s)               Fastest race lap gap (s)
                            |  Midfield   ##### 1.54     Midfield   ######## 2.69
                            |  Haas       #### 1.25      Haas       ####### 2.51
                            |  Close      ### 0.95       Close      ##### 1.90
                            |  Top four   # 0.39         Top four   ## 0.72
                            |  Table: avg qualifying, avg finish, places gained, finishing rate
                            |  for the four groups
                            |  Note: race lap gap uses one lap per driver per race.
                            |  Framed question 1 · two ranked bars + table
```

### Screen 2. Reliability

```
SIDEBAR                     | Haas's cars broke in 12.5% of entries, more than the close
Through round  [====|] 12   | rivals' 9.7%, but failures cost only 0.07 points per entry.
                            |
                            | [Mechanical failures] [Points lost / entry] [Incidents         ]
                            | [12.5%              ] [0.07               ] [4.2%              ]
                            | [+2.8% vs close     ] [-0.12 vs close     ] [+2.8% vs close    ]
                            |
                            | -- Failures cost Haas little because it starts near the back --
                            |  Points lost / entry         | What a grid slot is worth
                            |  Top four  ########## 0.92   |  Top four  ########## 10.96
                            |  Close     ## 0.19           |  Close     ## 2.26
                            |  Midfield  ## 0.15           |  Midfield  # 1.37
                            |  Haas      # 0.07            |  Haas      # 0.85
                            |  Labelled: estimate, expected points from the grid slot
                            |  At the close rivals' grid slots, Haas's 12.5% failure rate
                            |  would cost 0.28 points per entry, against their 0.19 (AC-27)
                            |  Framed question 4 · two ranked bars side by side
                            |
                            | -- Haas fails more often than the close rivals and top four --
                            |  Midfield   ########## 19.4%  (28 of 144)
                            |  Haas       ###### 12.5%      (3 of 24)
                            |  Close      ##### 9.7%        (7 of 72)
                            |  Top four   ##### 9.4%        (9 of 96)
                            |  Table: incident rate with counts, four groups
                            |  Framed question 3 · percent bars + table
```

### Screen 3. Pit lane

```
SIDEBAR                     | Haas's median stop is 1.50 s slower than its close rivals',
Through round  [====|] 12   | and slower than every group's.
                            |
                            | [Per-stop gap   ] [Per-stop gap   ] [Per-stop gap   ] [Stops per car  ]
                            | [+1.50 s        ] [+1.30 s        ] [+1.88 s        ] [1.60           ]
                            | [vs close rivals] [vs midfield    ] [vs top four    ] [+0.05 vs close ]
                            |
                            | -- Haas's stop averages 1.50 s slower than its close rivals' --
                            |  s  |      .     .
                            |     |  .  / \ ./ \  .--.        line: per-race gap to close rivals
                            |   0 |-/--------------------    rounds 1 to 12
                            |  Note: pit-lane time includes driving through the lane.
                            |  Framed question 5 · line
                            |
                            | -- Haas stops about as often as its rivals --------------------
                            |  Top four   ####### 1.76
                            |  Midfield   ###### 1.65
                            |  Haas       ###### 1.60
                            |  Close      ###### 1.55
                            |  Table: per-race pit-lane time gap vs each group, 11 races
                            |  Note: the per-race gap swings with each team's number of stops.
                            |  Framed question 6 · ranked bars + table
```

### Screen 4. How teams climbed

```
SIDEBAR                     | In 8 of 12 climbs from 7th or lower to 5th or higher, the Q1 gap
Climb  [All climbs  v]      | improved most, Haas's own 2017-18 climb included.
                            |
                            | [Climbs found   ] [Q1 gap led     ] [Haas 17-18 Q1 rk]
                            | [12             ] [8 of 12        ] [9th->4th        ]
                            | [since 2006     ] [vs 3 finishing ] [climb 8th->5th  ]
                            |
                            | -- One-lap speed is what climbing teams improved most --------
                            |  Q1 gap            ######## 8
                            |  Finishing rate    ### 3
                            |  Pit stops         ## 2
                            |  Mechanical fail.  # 1
                            |  Note: ties count for each tied cause. Twelve climbs show
                            |  patterns, not a formula; 2026 brought a major rules reset.
                            |  Framed question 8 · count bars
                            |
                            | -- The twelve climbs, rank by rank ----------------------------
                            |  Table: team, seasons, position from->to, rank change on five
                            |  measures, cause that changed most, middle-year column (Renault
                            |  2016-18, McLaren 2017-19)
                            |  Framed questions 7 and 8 · table
```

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
- Points per start or per entry, and seconds, to two decimals (1.41,
  1.50 s): `spec.md` states every figure to two decimals and the board ties
  them out at that precision.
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
