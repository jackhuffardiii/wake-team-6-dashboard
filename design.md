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

First agreed with Mariana Pestana (Design Lead) on 2 December 2026, driven by
Simon Malone. Redrawn on 7 December 2026 for the answer-first restructure
(`answer-first-restructure-spec.md`): five screens in order of points at
stake, screen 1 gives the answer and each later screen backs up one part of
it. Groups everywhere: Haas, close rivals (positions 5 to 8 except Haas),
midfield (everyone outside the top four except Haas), top four.

| # | Screen | Chart above the fold | Why | One click down | Tiles |
|---|---|---|---|---|---|
| 1 | Where the points go | Bars from a zero line, four parts of the 1.18 gap to the close rivals: starting position, race pace and everything else, breakdowns, crashes. Below it, climb arrows for the six turnarounds from 7th or 8th to 4th or 5th | Which part to fix first, in five seconds; then proof that teams in Haas's spot have climbed, and what changed | The same split against the midfield, the top-four gap, the grid-curve range note, the front-to-close-rivals line, the standings tie-out as a timing tower | Points per start (vs close rivals) · starting position cost · standings position and points (vs 6th) |
| 2 | Qualifying speed | The starting grid of cars (Make it yours: it leads the screen, a third chart above the fold, approved by Jack Huffard), then two ranked bar charts side by side: Q1 gap (four groups) and the count of climbs where each cause changed most | The biggest part of the gap, and that climbing teams fixed it first | The climb dropdown and the climbs table with its middle-year column | Q1 gap (vs close rivals) · average qualifying position (vs close rivals) · climbs where Q1 gap led |
| 3 | Race pace | Ranked bars of the race pace and everything else part, against the close rivals and the midfield | Shows Haas is ahead here, so it is not where the money goes | Fastest race lap gap, average finishing position and places gained, as a timing tower | Race pace part (vs close rivals) · fastest race lap gap (vs close rivals) · places gained (vs close rivals) |
| 4 | Reliability | Two ranked bar charts side by side: mechanical failure rate with counts, and what a grid slot is worth | Haas breaks down more often but loses little, because it starts near the back | Finishing rate and incident rate as a timing tower; points lost per entry, labelled an estimate | Mechanical failure rate (vs close rivals) · grid slot worth (vs close rivals) · breakdowns part of the gap |
| 5 | Pit lane | Ranked bars of the per-stop gap against the three groups, and a line of the per-stop gap race by race against the close rivals | The season answer, then whether it is steady | Per-race pit-lane time gap and stops per classified car, as a timing tower | Per-stop gap vs close rivals · vs midfield · vs top four |

Numbers in the drawings are the spec's round 12 figures, for scale only.
Every screen carries the checkered strip at the top and the "Through round"
slider in the sidebar.

### Screen 1. Where the points go

```
SIDEBAR                     | ▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚ (checkered strip)
▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚     | Put 2027 money into qualifying speed: starting position costs Haas 1.41 points per start against its
Through round  [====|] 12   | close rivals, more than the whole 1.18 gap
After the <round 12 GP>     |
                            | [Points per start ] [Starting position] [Standings      ]
                            | [0.83             ] [cost 1.41        ] [7th, 21 pts    ]
                            | [-1.18 vs close   ] [largest part     ] [-42 pts vs 6th ]
                            |
                            | -- Race pace is the one part that runs in Haas's favor --------
                            |  Waterfall, against close rivals
                            |  Qualifying speed (where Haas starts)|████████████ +1.41  (Haas red)
                            |  Reliability (breakdowns)          |            █ +0.07
                            |  Crashes                           |             ▌ +0.03
                            |  Race pace and everything else     |          ███ -0.32
                            |  Gap to the close rivals           |[□□□□□□□□□□] 1.18  (outlined)
                            |  Note: Haas's pit stops are 1.50 s slower than the close rivals'.
                            |
                            | -- Six teams have climbed from 7th or 8th to 4th or 5th since --
                            |    2006; qualifying speed changed most in 4 of the 6
                            |                         8th   7th   6th   5th   4th
                            |  ▌Red Bull 06-07               o───────────>        pit stops
                            |  ▌Williams 06-07         o───────────────────────>  finishing
                            |  ▌Renault 09-10          o─────────────────>        Q1 gap, pit
                            |  ▌Haas 17-18             o═════════════════>        Q1 gap (red)
                            |  ▌Racing Point 19-20           o─────────────────>  Q1 gap
                            |  ▌Aston Martin 22-23           o───────────>        Q1 gap
                            |  Note: 2026 brought a major rules reset, so history shows
                            |  patterns, not a formula.
                            |
                            | ▸ Against the midfield, the top four, and the tie-out
                            |    split bars vs midfield (gap 0.26): 0.51, -0.20, breakdowns
                            |    -0.05, crashes 0.01, no reason given -0.01
                            |    top four: gap 10.34, starting position 10.11
                            |    grid-curve range note; front-to-close-rivals line (7.30x)
                            |    standings tie-out, timing tower, every team with its chip
```

▌ is the team's livery chip. ▸ is a closed expander.

### Screen 2. Qualifying speed

```
SIDEBAR                     | ▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚
Through round  [====|] 12   | Haas is 0.30 s a lap slower than its close rivals in Q1;
                            | closing that gap is worth 3.25 grid places and 1.25 points
                            | per start (2026 curve; added by Jack Huffard, 8 December 2026)
                            |
                            | [Q1 gap         ] [Avg qualifying  ] [Q1 gap led      ]
                            | [1.25 s         ] [15.21           ] [8 of 12 climbs  ]
                            | [+0.30 s vs close] [-3.40 vs close ] [since 2006      ]
                            |
                            | -- Haas lines up 15th on average, 3.40 places behind its close -
                            |    rivals
                            |    starting grid of team cars in livery, two per team, lights
                            |    centered over a checkered start line, each slot with its
                            |    points per start, no group chips:
                            |      P1 [Mercedes · 20.72]   P2 [Mercedes · …]
                            |      ...            Top four
                            |      · · · · · · · · · ·  (after P8)  · · · · · · · ·
                            |      ...      Close rivals and Haas
                            |      P15 [Haas, red]         P16 [Haas, red]
                            |      · · · · · · · · · · (after P16)  · · · · · · · ·
                            |      ...        Back of the grid
                            |
                            | -- Haas is 1.25 s off the  ----  -- The Q1 gap changed most ----
                            |    fastest Q1 lap, ahead only       in 8 of 12 climbs
                            |    of the midfield
                            |  Midfield   ████ 1.54          Q1 gap          ████████ 8
                            |  Haas       ███ 1.25 (red)     Finishing rate  ███ 3
                            |  Close      ██ 0.95            Pit stops       ██ 2
                            |  Top four   █ 0.39 (purple)    Mech. failure   █ 1
                            |                                Note: ties count for each cause.
                            |
                            | ▸ The twelve climbs, rank by rank
                            |    climb dropdown; table of rank changes, cause that changed
                            |    most, middle-year column; note: twelve climbs show patterns
```

### Screen 3. Race pace

```
SIDEBAR                     | ▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚
Through round  [====|] 12   | Race pace gains Haas 0.32 points per start on its close rivals
                            |
                            |
                            | [Race pace part ] [Race lap gap   ] [Places gained  ]
                            | [-0.32          ] [2.51 s         ] [1.65           ]
                            | [Haas ahead     ] [+0.61 s vs close] [+0.07 vs close ]
                            |
                            | -- Haas is ahead of the close rivals (0.32) and the midfield (0.20)
                            |  vs close rivals  ████|  -0.32
                            |  vs midfield        ██|  -0.20
                            |  Note: a remainder; it holds whatever grid slot and finishing
                            |  don't explain.
                            |
                            | ▸ Lap gap, finishing position, places gained
                            |    timing tower, four groups; note: one lap per driver per race
```

### Screen 4. Reliability

```
SIDEBAR                     | ▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚
Through round  [====|] 12   | Haas breaks down more often than its close rivals (12.5% vs
                            | 9.7%), but that costs only 0.07 of the 1.18 gap
                            |
                            | [Mech. failures ] [Grid slot worth] [Breakdowns part]
                            | [12.5%          ] [0.85           ] [0.07           ]
                            | [+2.8% vs close ] [-1.41 vs close ] [of the 1.18 gap]
                            |
                            | -- The midfield fails most --  -- From Haas's grid slots a ---
                            |    often; Haas is 2nd              start is worth 0.85 points,
                            |                                    the lowest of any group
                            |  Midfield  ████ 19.4% (28/144)  Top four ████████ 10.96
                            |  Haas      ███ 12.5% (3/24)     Close    ██ 2.26
                            |  Close     ██ 9.7% (7/72)       Midfield █ 1.37
                            |  Top four  ██ 9.4% (9/96)       Haas     ▌ 0.85
                            |  At the close rivals' grid slots, Haas's 12.5% failure rate
                            |  would cost 0.28 points per entry, against their 0.19 (estimate).
                            |
                            | ▸ Finishing, incidents and points lost
                            |    timing tower: finishing rate, incident rate with counts;
                            |    "Failures cost Haas less than any other group, because it
                            |    starts so far back": points lost per entry, an estimate
```

### Screen 5. Pit lane

```
SIDEBAR                     | ▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚
Through round  [====|] 12   | Haas has the slowest stops of any group, 1.50 s behind its
                            | close rivals
                            |
                            | [Per stop vs    ] [Per stop vs    ] [Per stop vs    ]
                            | [close rivals   ] [midfield       ] [top four       ]
                            | [+1.50 s        ] [+1.30 s        ] [+1.88 s        ]
                            | [Haas slower    ] [Haas slower    ] [Haas slower    ]
                            |
                            | -- Haas loses 1.30 s to ---  -- Haas was slower than its close -
                            |    1.88 s a stop to every      rivals in 11 of 12 races
                            |    group
                            |  vs top four ████ 1.88 s       s |    .     .
                            |  vs close    ███ 1.50 s          |  ./ \ ./ \  .--.
                            |  vs midfield ███ 1.30 s        0 |-/----------------- R1 to R12
                            |  Note: pit-lane time includes driving through the lane.
                            |
                            | ▸ Time per race and stops per car
                            |    timing tower: per-race pit-lane time gap vs each group,
                            |    stops per classified car; note: the per-race gap swings
                            |    with each team's number of stops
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

- Each screen opens with the checkered strip (`charts.checkered_strip`), then
  one sentence stating the main takeaway, then a row of up to three headline
  numbers (`charts.kpi_row`), each shown against a comparison: the close
  rivals, a target, or the average.
- Then at most two charts, the ones that answer the screen's question.
  Everything else sits one click down in `st.expander`, one level deep, never
  an expander inside an expander.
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
| Exact values someone will look up | A timing tower: a table with position numbers, team chips and gaps, styled like the broadcast tower | `charts.timing_tower` |
| Parts of a gap, some of them negative | Horizontal bars from a zero line: costs right, gains left; the largest cost in Haas red | `charts.split_bar` |
| Parts that add up to a gap (screen 1) | A waterfall from zero: costs first, largest on top, then gains, each floating from where the last ended; the total as an outlined bar at the bottom; the largest cost in Haas red; parts named by budget lever | `charts.waterfall` |
| How often each item was the answer, across cases | Horizontal bars of counts, largest at the top | `charts.ranked_bar(kind="count")` |
| Where teams moved from and to, across seasons | One row per climb with an arrow from start position to finish position, labelled with its cause (a slope chart would hide climbs that share a start and finish) | `charts.climb_arrows` |
| Average positions on the grid | A two-column starting grid of top-down cars under the five starting lights: each 2026 team takes two slots in the order of its average qualifying position, in its livery; a labelled dotted line marks where the top four's teams end, then the close rivals' and Haas's; no group chips (Jack Huffard, 8 December 2026) | `charts.starting_grid` |

Anything else (a distribution, two measures against each other): agree on
the chart with the team before building it, and add a row here.

### Words

- Every section's headline states its takeaway with the number, computed
  from the data: "The South earns 35% of sales", not "Sales by region"
  (`charts.headline`). Chart headings follow the same rule.
- One idea per headline. A second idea gets its own heading, usually on the
  chart that shows it. Read in order, the five screens' top headlines tell
  the whole story (from slide-craft, approved by Jack Huffard, 8 December 2026).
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

### Color and type

- A dark timing-screen base: background `#15151E`, panels `#1F1F2B`, text
  `#F0F0F3`, secondary text `#9A9AA6`.
- Haas is always Haas red (`#E6002D`); the other groups are gray. Purple
  (`#C77DFF`) marks the best group on a chart, like a fastest sector.
- Red no longer marks a loss. A loss reads from the bar's direction and its
  label.
- Haas red and purple fill bars, arrows and chips only. Every label and
  number is drawn in the text or secondary text color, so text keeps a
  contrast of at least 4.5 to 1 (text 15.9, secondary 6.5 on the
  background); fills keep at least 3 to 1 (Haas red 3.8, purple 6.7).
- Wherever a single team appears (the climbs, the tie-out, group
  membership), a small chip in its livery color sits beside its name
  (`charts.team_chip`; colors in `charts.LIVERY`, our own picks, keyed on
  today's team, so Renault shows Alpine's color). No real logos, ever.
  The grid's cars are our own drawing in the same livery colors. Ferrari
  is a deeper red (`#A6051A`) than Haas red, so only Haas reads as Haas.
- Titillium Web for headlines and numbers.
- A category keeps the same color on every chart.
- Color never carries a meaning alone: the headline or a label says it too.
- Nothing decorative beyond the checkered strip and, from Make it yours,
  the five starting lights over the screen 2 grid (a lamp red, `#FF1E1E`,
  that never marks data): no 3-D, no background images, gridlines only
  where reading a value needs them.

### When there is nothing to show

- A filter that leaves no rows shows a short note (`charts.nothing_to_show`)
  in place of an error or an empty chart.
