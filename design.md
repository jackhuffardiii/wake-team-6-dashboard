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
it. Screens 3 to 5 redrawn on 8 December 2026 for clarity (Issue #29, driven by
Simon Malone) to match screen 2's look: Race pace and Reliability each lead
with one quadrant chart, Pit lane with a stopwatch strip of stop times. Groups everywhere: Haas,
close rivals (positions 5 to 8 except Haas), midfield (everyone outside the top
four except Haas), top four.

| # | Screen | Chart above the fold | Why | One click down | Tiles |
|---|---|---|---|---|---|
| 1 | Where the points go | Bars from a zero line, four parts of the 1.18 gap to the close rivals: starting position, race pace and everything else, breakdowns, crashes. Below it, climb arrows for the six turnarounds from 7th or 8th to 4th or 5th | Which part to fix first, in five seconds; then proof that teams in Haas's spot have climbed, and what changed | The same split against the midfield, the top-four gap, the grid-curve range note, the front-to-close-rivals line, the standings tie-out as a timing tower | Points per start (vs close rivals) · starting position cost · standings position and points (vs 6th) |
| 2 | Qualifying speed | The starting grid of cars (Make it yours: it leads the screen, a third chart above the fold, approved by Jack Huffard), then two ranked bar charts side by side: Q1 gap (four groups) and the count of climbs where each cause changed most | The biggest part of the gap, and that climbing teams fixed it first | The climb dropdown and the climbs table with its middle-year column | Q1 gap (vs close rivals) · average qualifying position (vs close rivals) · climbs where Q1 gap led |
| 3 | Race pace | A quadrant chart: race lap gap across, places gained up, one labelled dot per group, dashed lines crossing at the close rivals; then one sentence that reads it | Haas lands in "slower laps, gains more places": the reason race pace is in Haas's favour, in one look | Fastest race lap gap, average finishing position and places gained, as a timing tower | Gained in the race (points per start) · race lap gap (slower or quicker) · places gained a race (more or fewer); the note says each tile compares Haas with its close rivals |
| 4 | Reliability | One quadrant chart in place of two: mechanical failure rate across, points lost per entry up, each dot labelled with its count, dashed lines crossing at the close rivals | Haas lands in "breaks down more, costs less": both halves of the answer in one chart | Why: what a grid slot is worth, with the 0.28 against 0.19 sentence; finishing rate and incident rate as a timing tower | Mechanical failures (close rivals' rate in words) · points lost per entry (close rivals' figure in words) · Haas failures, "3 of 24", with what one more would make the rate |
| 5 | Pit lane | A stopwatch strip: each group's typical stop (the mean of its per-race median stop) as a dot on its own lane, the axis zoomed in on the times, Haas red, the quickest group purple, each label carrying its gap to Haas | Real stop times, with the 1.5 s gap visible; Haas's dot minus a group's is that group's tile | The per-stop gap race by race against all three groups as a table; per-race pit-lane time gap (Haas the baseline) and stops per classified car, as a timing tower; a note on why it covers 11 races | Per stop vs close rivals · vs midfield · vs top four |

Numbers in the drawings are the spec's round 12 figures, for scale only.
Every screen carries the livery band (the checkered strip) at the top and the "Through round"
slider in the sidebar.

### Home: the cover page (where the app opens; #31, Make it yours)

One laptop screen (1366 x 768), no scrolling (Simon Malone, 8 December 2026).
In a narrower window the rows wrap instead of cutting text off: the car steps
aside, the answer and data tiles stack, and on a phone the tiles go two by two.

```
SIDEBAR (no slider)         | ┃ ●●●●● starting lights                                   ┃
Home                        | ┃ HAAS F1 TEAM · 2027 CAR BUDGET · BAN 6020, TEAM 6       ┃
1. Where the points go ...  | ┃ Where should Haas spend      ═══ ═══   [Haas car, red, ┃
                            | ┃ its 2027 car budget?           ═══       at speed]     ┃
                            | ┃ lede: Elena, the board on 3 September                   ┃
                            | [Start with the answer] (red)  [Read Elena's brief] (popup)
                            |
                            | ━ THE ANSWER, THROUGH ROUND 12   ━ THE DATA: GRIDLINE, EVERY F1 RACE
                            | [Gap to rivals][Grid position ][Pit stop]  [Seasons][Grands Prix][Race results][Pit stops]
                            | [1.18         ][1.41          ][+1.50 s ]  [77     ][1,161      ][27,555      ][22,472   ]
                            |
                            | ━ FIVE SCREENS, ONE QUESTION EACH
                            | → 1. Where the points go  → 2. Qualifying speed  → 3. Race pace ...
```

The brief is word for word, one click away in a popup. The cover's numbers
are the latest round's (no slider). The three answer tiles match screens 1
and 5; the database tiles reconcile to independent SQL (tests/test_cover.py).
Drawn by `charts.cover_compact`, `cover_hero`, `cover_label` and `kpi_row`.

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
                            |  note: ... Each tile compares Haas with its close rivals.
                            |
                            | [Gained in the race ] [Race lap gap       ] [Places gained a race]
                            | [0.32               ] [2.51 s             ] [1.65                ]
                            | [points per start   ] [0.61 s slower      ] [0.07 more           ]
                            |
                            | -- Slower over a lap, but Haas makes up places in the race ----
                            |  Quicker laps, gains more  ┆     Slower laps, gains more
                            |  places up                 ┆              ● Midfield
                            |  - - - - - - - - - - - - - ● Close rivals - ● Haas (red) - -
                            |                            ┆
                            |   ● Top four               ┆
                            |  Quicker laps, gains fewer ┆     Slower laps, gains fewer
                            |      race lap gap to the fastest car (slower →)
                            |  Note: cars that start further back have more cars to pass, so
                            |  places gained favours teams at the back of the grid, Haas included.
                            |  Haas's fastest race laps are 0.61 s slower than its close
                            |  rivals', yet it gains 1.65 places a race, 0.07 more than they
                            |  do. Once starting position and finishing are set aside, the
                            |  race is worth 0.32 points per start more to Haas than to the
                            |  close rivals and 0.20 more than to the midfield.
                            |  Quadrant (quadrant), dashed lines cross at the close rivals
                            |
                            | ▸ Lap gap, finishing position, places gained
                            |    timing tower, four groups; note: one lap per driver per race
```

### Screen 4. Reliability

```
SIDEBAR                     | ▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚▚
Through round  [====|] 12   | Breakdowns cost Haas little only because it starts near the
                            | back: from its close rivals' grid slots they would cost 0.28
                            | points per entry, more than the close rivals' 0.19
                            |  note: points lost is an estimate (see below)
                            |
                            | [Mechanical failures] [Points lost / entry] [Haas failures      ]
                            | [12.5%              ] [0.07               ] [3 of 24            ]
                            | [Close rivals 9.7%  ] [Close rivals 0.19  ] [One more: 16.7%    ]
                            |
                            | -- Haas sits in the "breaks down more, costs less" corner, -----
                            |    compared with its close rivals
                            |  Breaks down less,   ┆              Breaks down more,
                            |  costs more          ┆              costs more
                            |  ● Top four (9 of 96)┆
                            |  - - - - - - - - - - ● Close rivals (7 of 72) - - ● Midfield (28 of 144)
                            |                      ┆   ● Haas (3 of 24) (red)
                            |  Breaks down less,   ┆              Breaks down more,
                            |  costs less          ┆              costs less
                            |      mechanical failure rate (breaks down more →);
                            |      up: points lost per entry (costs more ↑), no tick below 0
                            |  Note: points lost is an estimate, from the grid slot's expected
                            |  points on the 2026 curve.
                            |  Quadrant (quadrant), dashed lines cross at the close rivals
                            |
                            | ▸ Why failures cost Haas little, and finishing and incidents
                            |    "Why: Haas starts near the back, where a start is worth 0.85
                            |    points": grid-slot value bars, four groups; the 0.28 against
                            |    0.19 sentence (estimate); timing tower: finishing rate,
                            |    incident rate with counts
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
                            | -- Haas's typical stop takes 24.72 s, the slowest of any group
                            |                    22.50 s   23.00 s   23.50 s   24.00 s   24.50 s
                            |  Top four (1.88 s quicker) ━━━●━━━━━━━━━━━━━━━━━━━━━━  22.84 s (purple)
                            |  Close rivals (1.50 s quicker) ━━━━━━●━━━━━━━━━━━━━━  23.22 s
                            |  Midfield (1.30 s quicker) ━━━━━━━━━●━━━━━━━━━━━━━━  23.43 s
                            |  Haas                      ━━━━━━━━━━━━━━━━━━━━━━●━  24.72 s (red)
                            |  Note: pit-lane time includes driving through the lane. Gaps are
                            |  worked out before rounding, so one can differ by 0.01 s from the
                            |  difference of the times shown.
                            |  Stopwatch strip (stopwatch): axis zoomed in, not from zero
                            |
                            | ▸ Race by race, time per race and stops per car
                            |    "Haas was slower than its close rivals in 11 of 12 races":
                            |    sector squares (sector_squares): one square per race, rounds
                            |    1-12 underneath, rows vs close rivals / vs midfield / vs top
                            |    four, each row's name and "slower in X of N" above it (so the
                            |    squares keep the full width on a phone); yellow where Haas was
                            |    slower, purple where quicker, hover for the seconds;
                            |    timing tower: per-race pit-lane time gap (Haas the baseline,
                            |    "Haas spends more/less"), stops per classified car; note: the
                            |    per-race gap swings with the number of stops, and covers the
                            |    11 races with a classified Haas car
```

---

## Make it yours

We made three things our own. Why for all three: the dashboard is for an F1
team, and it should look like it belongs on the pit wall.

The cover page (#31). The app opens on one laptop screen with the question,
the answer in three numbers, the gridline database in four, and Elena's
brief a click away.

The starting grid (#48). Screen 2 leads with the field drawn as F1 cars,
lined up in grid order under five starting lights, so Haas's spot near the
back is the first thing you see.

The livery (Jack Huffard, 8 December 2026). The whole dashboard wears an F1
livery: a high-tech car in carbon black,
Haas red and bright white. The page is near
black with a faint carbon weave and a red glow in the top corner. The
checkered strip became a livery band: a red flash cut on the diagonal, two
white pinstripes, then the checkered flag. Headlines are white, heavy and
italic, each behind a small red-and-white flash. Number tiles are carbon
panels with a red top edge and a cut corner. The sidebar is black, edged in
red. Buttons are red or carbon parallelograms in capitals. The cover's title
is set in capitals, beside a red and a white racing stripe. Data colors did not change: Haas is still Haas red and the best group
still purple. Every text color still clears 4.5 to 1, and
`tests/test_livery.py` checks it.

---

## Style rules

These are the house style. Until Make it yours, change a rule only for a
reason the stakeholder gives; in Make it yours the look is the team's to
change, with this file updated in the same commit.

### Page

- Each screen opens with the livery band (`charts.checkered_strip`), then
  one sentence stating the main takeaway, then a row of up to three headline
  numbers (`charts.kpi_row`), each shown against a comparison: the close
  rivals, a target, or the average.
- Then at most two charts, the ones that answer the screen's question.
  Everything else sits one click down in `st.expander`, one level deep, never
  an expander inside an expander.
- Filters sit in the sidebar and apply to the whole screen. Their defaults
  show the most recent complete period.
- The cover page, where the app opens, is the exception to the rules above:
  it shows the database's name and the stakeholder brief, word for word (one
  click away, in a popup, so the cover fits one screen), and
  needs no takeaway, headline numbers, or filters. How it looks is the
  team's, from Make it yours.

### Choosing a chart

Every chart must read on a phone (375 px) and in a half-screen window (800 px)
as well as on a laptop: labels sit where the plot keeps its width (under an
arrow, above a row, on two lines in a corner), never past the edge.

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
| Two measures against each other, a few items (screens 3 and 4) | A quadrant chart: one labelled dot per group, Haas red, dashed lines crossing at the close rivals, each corner named in words ("breaks down more, costs less"); no tick below zero when no value is (Simon Malone, 8 December 2026) | `charts.quadrant` |
| Race-by-race faster or slower (screen 5) | Sector squares: one square per race and comparison, yellow where Haas was slower, purple where quicker, like the sector colours on the timing screens; the seconds on hover, each row's name and its "slower in X of N" count above the row (Simon Malone, 8 December 2026) | `charts.sector_squares` |
| Times that differ by little (screen 5) | A stopwatch strip: one dot per group on its own lane, the axis zoomed in on the times rather than starting at zero, quickest on top in purple, Haas red, each dot carrying its time (Simon Malone, 8 December 2026) | `charts.stopwatch` |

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
  `total_revenue`. Sentence case. The one exception is tile labels, which
  the livery (Make it yours) sets in spaced capitals.

### Numbers

- Money in whole dollars ($1,234), with cents under $10 ($5.65); counts
  with separators (1,234); percentages to one decimal (12.3%).
- Points per start or per entry, and seconds, to two decimals (1.41,
  1.50 s): `spec.md` states every figure to two decimals and the board ties
  them out at that precision.
- Bars start at zero.

### Color and type

- The team's livery (Make it yours): a carbon-black background `#07070A`,
  carbon panels `#131317`, bright white text `#FFFFFF`, secondary text
  `#A7A7B2`. `charts.livery()` applies the look to every screen.
- Haas is always Haas red (`#E6002D`); the other groups are gray. Purple
  (`#C77DFF`) marks the best group on a chart, like a fastest sector.
- Red no longer marks a loss. A loss reads from the bar's direction and its
  label. On the sector squares, yellow (`#FFD12E`) marks a race where Haas
  was slower, as a yellow sector does on the timing screens (Simon Malone,
  8 December 2026).
- On charts, Haas red and purple fill bars, arrows and chips only, and Haas
  red always means Haas. Off the charts, Haas red is the livery's decoration
  (the livery band, tile top edges, the sidebar edge, headline flashes and
  buttons) and never carries data. Every label and
  number is drawn in the text or secondary text color, so text keeps a
  contrast of at least 4.5 to 1 (text 20.1, secondary 8.4 on the
  background); fills keep at least 3 to 1 (Haas red 4.2, purple 7.5).
  `tests/test_livery.py` checks these, and that `.streamlit/config.toml`
  matches `dashboard/charts.py`.
- Wherever a single team appears (the climbs, the tie-out, group
  membership), a small chip in its livery color sits beside its name
  (`charts.team_chip`; colors in `charts.LIVERY`, our own picks, keyed on
  today's team, so Renault shows Alpine's color). No real logos, ever.
  The grid's cars are our own drawing in the same livery colors. Ferrari
  is a deeper red (`#A6051A`) than Haas red, so only Haas reads as Haas.
- Titillium Web for headlines and numbers; headlines and headline numbers in
  heavy italic (900), tile labels in spaced capitals.
- A category keeps the same color on every chart.
- Color never carries a meaning alone: the headline or a label says it too.
- Nothing decorative beyond what Make it yours added: the livery band
  (red flash, white pinstripes, checkered flag), the faint carbon weave and
  red glow behind the page, the red-and-white flash before each headline,
  the red edges on tiles, sidebar and tables, and the five starting lights
  over the screen 2 grid (a lamp red, `#FF1E1E`, that never marks data).
  None of these carries data. No 3-D, no pictures, gridlines only where
  reading a value needs them.

### When there is nothing to show

- A filter that leaves no rows shows a short note (`charts.nothing_to_show`)
  in place of an error or an empty chart.
