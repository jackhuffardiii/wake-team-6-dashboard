# Answer-first restructure

Rebuild the Haas 2027 budget dashboard so its first screen ranks the budget areas in points per start against the close rivals, and each later screen backs up one bar of that chart with one or two charts. Due in two days (9 December 2026).

Status: approved by Jack Huffard, 7 December 2026.

## Problem

- **P1** Each screen answers one of Elena's questions in its own unit (seconds, places, percent, ranks), in the order she asked them, so she has to compare the four budget areas herself. The main finding (starting position costs 1.41 of the 1.18 points-per-start gap to the close rivals) sits halfway down screen 1, under tiles, a six-measure table, a tie-out table and three notes.
- **P2** Finishing cost (0.09) already includes breakdowns, and no screen separates breakdowns from crashes. The reliability figures on screen 2 (0.07 per entry, 0.28 at the close rivals' grid slots) confuse more than they answer.

## Users

- **U1** Elena Varga, Deputy Team Principal: reads screen 1 to build her recommendation to Ayao Komatsu.
- **U2** The board: ties every figure out against the official standings.
- **U3** The class: Jack's team presents the dashboard in two days.

## Architecture

- **ARCH** Five screens in order of points at stake: 1. Where the points go (the answer) → 2. One-lap speed → 3. Race pace → 4. Reliability → 5. Pit lane. Each later screen zooms in on one bar of screen 1. Detail sits one click down, inside an expander.

## v1 scope

- **S1** Screen 1, "Where the points go": one bar chart from a zero line (`charts.split_bar`) of the 1.18 gap to the close rivals, in four parts: starting position 1.41, race pace and everything else -0.32, finishing lost to breakdowns (about 0.07), finishing lost to crashes (about 0.03). A one-line note gives the pit-lane gap in seconds. Behind a click: the same chart against the midfield, the top-four gap, the standings tie-out, the grid-slot curve range.
- **S2** Screen 2, "One-lap speed": Q1 gap to fastest as ranked bars (four groups), beside ranked bars counting the climbs since 2006 where each cause changed most (Q1 gap in 8 of 12). Behind a click: average qualifying position, the climb dropdown and the climbs table with its middle-year column (today's screen 4).
- **S3** Screen 3, "Race pace": the race pace and everything else part against the close rivals and the midfield as ranked bars (Haas ahead by 0.32 and 0.20). Behind a click: fastest race lap gap, average finishing position, places gained.
- **S4** Screen 4, "Reliability": mechanical failure rate as percent bars with counts, beside what a grid slot is worth (AC-27). Behind a click: incident rate table, points lost per entry (AC-10).
- **S5** Screen 5, "Pit lane": per-stop gap against the three groups as ranked bars (1.50 s, 1.30 s, 1.88 s), and the race-by-race gap to the close rivals as a line. Behind a click: stops per classified car, per-race pit-lane time gap.
- **S6** The "Through round" slider (PR #44) works on every 2026 figure on all five screens.
- **S7** Every screen: one headline sentence with its number, at most two charts above the expanders, no free-standing captions beyond one note.
- **S8** Screen 1, below the gap chart, "It has been done": one row per climb for the 6 climbs since 2006 that started at 7th or 8th and reached 4th or 5th (Red Bull 2006, Williams 2006, Renault 2009, Haas 2017, Racing Point 2019, Aston Martin 2022), with an arrow from start position to finish position, Haas's own 2017 to 2018 climb in the accent color, each labelled with the cause that changed most. Headline: six teams have done it, Haas included, and qualifying speed changed most in 4 of the 6. One note: 2026 brought a major rules reset, so history shows patterns, not a formula.
- **S9** F1 look across every screen: a dark timing-screen base (near-black carbon background, white text), Haas always in its livery red, other groups in grays, purple marking the best group (like a fastest sector). Losses read from bar direction and labels, not red.
- **S10** Livery color chips: a small bar in each team's livery color beside its name wherever a single team appears (the climbs, the standings tie-out, the group membership note).
- **S11** Timing-tower tables: tables styled like the broadcast tower, with position numbers, team chips and gaps in seconds.
- **S12** A thin checkered-flag strip at the top of each screen and in the sidebar.
- **S13** Titillium Web, a free Google font close to F1's older broadcast lettering, for headlines and numbers.
- **S14** Screen 2 (speed) draws average qualifying position as a two-column starting grid: Haas, the close rivals, the midfield and the top four placed in their grid slots (15.21, 11.81, 15.21, 4.53).

## Not in v1

- **X1** later: converting pit-lane seconds to points. No published method; would be our own estimate.
- **X2** later: points per dollar. The data has no spending figures; the summary says so in one line.
- **X3** never: hand-judged "where would they have finished" reliability estimates. The board can't tie them out.
- **X4** later: the cover page and the team's own look (Issue #31, Make it yours).
- **X5** never: real team logos. They are trademarks on a public app and would mean downloading files from outside sources; livery chips (S10) carry the same recognition.

## Approach

- **A1** Spec first: `spec.md` screens, metric table and acceptance criteria rewritten for the five-screen order (Jada approves), `design.md` screen table and drawings redrawn (Mariana approves), both today, each in its own commit. Reason: the project rules require it, and the tests follow the spec.
- **A2** Reuse the tested functions in `dashboard/metrics.py`; the only new query is the finishing split (A3). Reason: two days leaves no room for new SQL beyond what the story needs.
- **A3** Finishing split: (the group's share of starts ending in a breakdown minus Haas's, and the same for crashes) times Haas's points per classified start (1.00), over starts, so the parts add up to finishing cost. Breakdown and crash use the reliability definitions in `spec.md`. Reason: the parts must add to the 0.09 the board already ties out.
- **A4** Locked tests on today's screens 1, 2 and 4 change only where a figure moves page or goes behind an expander; every value stays the same. Each change is listed in the pull request with Jada's approval.
- **A5** Page addresses: `points`, `speed`, `race-pace`, `reliability`, `pit-lane`. The `climbed` page goes away, folded into `speed`.
- **A6** Detail sits in `st.expander`, one level deep. Reason: the progressive-disclosure guidance found in the step-back review (two levels at most).
- **A7** PR #45 closes unmerged; `views/screen_reliability.py` (with the approved, uncommitted AC-27 work) carries into the restructure branch.
- **A8** The turnaround chart is one row per climb with an arrow from start to finish position (a slope chart would hide Haas 2017 behind Renault 2009, both 8th to 5th), a form `design.md` does not list yet: Mariana approves a new row in its chart table and a `charts.climb_arrows` helper in `dashboard/charts.py`. It filters the existing tested climbs to those starting at 7th or 8th; no new query. Reason: shows that it can happen and what it took, in one picture.
- **A9** The theme lives in two places that change together: `.streamlit/config.toml` (dark base, Haas red as primary color, Titillium Web) and the color constants in `dashboard/charts.py`. `design.md`'s Color rules are rewritten: Haas red replaces the blue accent, red no longer marks a loss, purple marks the best group. Mariana approves. Reason: one source for the look, as the project already does it.
- **A10** Livery colors are a small hand-entered map in `dashboard/charts.py`, keyed on today's `constructor_id`, for the 11 teams of 2026; the climbs use the team they are today (Renault shows Alpine's color, Racing Point Aston Martin's). Reason: the database has no color columns.
- **A11** The starting grid (S14), the checkered strip (S12) and the timing-tower tables (S11) are new forms: each gets a helper in `dashboard/charts.py` and a row in `design.md`, approved by Mariana.

## Data

- **D1** Points-per-start gap and its three parts (1.18 = 1.41 - 0.32 + 0.09): `points_gap_split`, verified by the AC-5 tests.
- **D2** Finishing split into breakdowns and crashes: new function over 2026 `race_result` starts. Rough check from the spec's own counts: breakdowns about 0.07, crashes about 0.03. Unverified until queried.
- **D3** Q1 gap, race lap gap, qualifying and finishing positions, places gained: existing functions, tested (AC-1 to AC-4, AC-22).
- **D4** Climbs where each cause changed most: existing functions, tested (AC-15 to AC-21, AC-23); Q1 gap changed most in 8 of 12, ties counted.
- **D5** Pit lane: per-stop gap 1.50 s, 1.30 s, 1.88 s (AC-11), per-race time gap and stops per car (AC-13, AC-14), tested at the data layer.
- **D6** The six climbs from 7th or 8th and their cause that changed most: `climbs` and `climb_changes`, already tested (AC-15, AC-18). Q1 gap changed most in Haas 2017, Racing Point 2019, Aston Martin 2022 and, tied with pit stops, Renault 2009.
- **D7** Team livery colors: not in the database (checked: no color, livery or logo column in any table). Typed by hand for alpine, aston-martin, audi, cadillac, ferrari, haas, mclaren, mercedes, racing-bulls, red-bull and williams.

## Success criteria

- **C1** Screen 1 shows the four-part chart, the parts add up to the 1.18 gap within 0.01, and a note gives the pit-lane gap in seconds.
- **C2** Every screen shows one headline sentence and at most two charts above its expanders.
- **C3** Every figure in `spec.md` has a test, and the finishing split has a reconciliation test against raw result rows.
- **C4** The full suite passes and the slider changes every 2026 figure on all five screens.
- **C5** The live app (Issue #30) shows all five screens before the presentation, and Jack has opened each one.
- **C6** Screen 1 shows the six climbs as arrows from start to finish position, Haas 2017 to 2018 highlighted, each labelled with its cause, and states that qualifying speed changed most in 4 of the 6; a reconciliation test checks the six against the standings rows.
- **C7** Every screen uses the dark base, Haas red, Titillium Web and the checkered strip; text and chart labels keep a contrast ratio of at least 4.5 to 1 on the dark background; tests still find every figure.

## Open questions and assumptions

- **Q1** Each screen keeps a row of up to three number tiles under its headline, as `design.md` requires. "Fewer words" means fewer captions and tables, not no tiles.
- **Q2** The slider changes every 2026 figure; the climbs history on screen 2 ignores it.
- **Q3** A non-finish that is neither a breakdown nor a crash (no reason given) becomes a small third part, "other", if any exist after round 12. Checked when the query runs.
- **Q4** Race pace keeps the name "race pace and everything else", since it is a remainder.
- **Q5** The close rivals are the main view everywhere; midfield and top four sit in the charts as context or behind a click.
- **Q6** Issues #24, #25 and #27 close into the one restructure Issue; #29 (polish) and #30 (final deploy) stay.
- **Q7** Two days holds only if both approvals land today. If time runs short, the race-by-race pit line (S5) is cut first.
- **Q8** The turnaround chart ignores the slider (it is history) and appears only on screen 1; screen 2 keeps the count across all 12 climbs as its backing chart.
- **Q9** The livery hex values are our own picks from each team's 2026 colors and have not been checked against official brand guides. Wrong shades change only the look, not a figure.
- **Q10** The F1 look is pulled forward from Make it yours (Issue #31) into this restructure; #31 keeps only the cover page.
- **Q11** If time runs short, cut in this order: the race-by-race pit line (S5), the starting grid (S14), the timing-tower styling (S11). The palette, font and chips stay.

## Build order

- **B1** Merge PR #44 (slider) after its review. Small.
- **B2** Spec and design changes, approved by Jada and Mariana, each in its own commit. About two hours.
- **B3** Open the "Answer-first restructure" Issue and branch; carry over `screen_reliability.py`; close PR #45, #24, #25, #27 into it. Small.
- **B4** Tests first: finishing split function and the five new screens; move the locked tests with approval. About three hours.
- **B5** Build the finishing split and screen 1. Runnable first: the summary chart on screen.
- **B6** Build screen 2 (speed, with the climbs moved in).
- **B7** Build screens 3, 4 and 5.
- **B8** Full suite, pull request, Sonnet review, decide findings, fix, merge.
- **B9** Final deploy (Issue #30); Jack opens every screen on the live link.
- **B10** Build the turnaround chart and its `charts.climb_arrows` helper as part of B5, after the gap chart is on screen.
- **B11** Theme first, inside B5: config, palette constants, font and checkered strip, so every screen is built in the new look from the start. About one hour; the chips, timing-tower tables and starting grid follow with their screens.

## How we build it

- **V1** Jack drives; Claude builds one failing test at a time, following `/dashkit:build-next`. One Issue, one branch, one pull request.
- **V2** One fresh Sonnet review agent checks the pull request against `spec.md` and `design.md` before merge.
- **V3** Jack checks every screen in the browser preview before merge and on the live link after deploy.
- **V4** Jada approves the spec and Mariana the design today; both are named in the commits and the pull request.
