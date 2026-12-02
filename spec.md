# Spec

## Stakeholder and decision

The primary reader is Elena Varga, Deputy Team Principal of the Haas F1 Team (a fictional person; the team, season and figures are real). Elena will use the dashboard to build a recommendation to Team Principal Ayao Komatsu on where Haas's 2027 car development budget goes: one-lap speed, race pace, reliability, or the pit crew. The board sets that budget on Thursday 3 September 2026 and is the second reader. It will check every figure against the official championship standings, and if one figure fails to tie out, it throws out the whole plan. Brief questions 1 to 3 compare Haas with the top teams; brief question 4 looks at any team that climbed from the midfield to the front in the last twenty seasons.

## Framed questions

Brief question 1: how many points does each gap cost us this season?

1. After round 12 of 2026, how far is Haas behind the top three constructors (positions 1 to 3 in the constructor standings) on one-lap speed, race pace and finishing? One-lap speed is average qualifying position and the gap to the fastest Q1 lap in each race, in seconds. Race pace is average finishing position in classified starts, average places gained or lost from the grid, and the gap to the fastest race lap in each race, in seconds. Finishing is the share of starts that end classified.
2. Converted to Grand Prix points per start, which of those three gaps costs Haas the most?

Brief question 2: how many points do breakdowns cost us compared with the top teams?

3. After round 12 of 2026, what share of Haas's race entries ended in a mechanical failure, compared with the top three? A mechanical failure is the car breaking (gearbox, brakes, hydraulics, engine and so on). Incidents (accidents, collisions, damage) are shown separately and don't count against reliability.
4. About how many Grand Prix points per entry did Haas's mechanical failures cost, compared with the top three's?

Brief question 3: how much less time do the top teams lose in the pit lane than we do?

5. After round 12 of 2026, comparing teams within the same race, how many seconds longer is Haas's median pit stop than the top three's?
6. Counting only classified starts, how many seconds of total pit-lane time per race does Haas lose compared with the top three?

Brief question 4: when teams have climbed from the midfield to the front in the last twenty seasons, what improved first, and by how much?

7. Between 2006 and 2025, which constructors finished 5th to 8th in the constructor standings and then 1st to 3rd within the next two seasons? Each climb counts once, from the last midfield season before the team reached the top three.
8. For each climb, from the last midfield season to the first top-three season, how much did the team's rank change on Q1 gap, average finishing position, finishing rate, mechanical failure rate and pit stops, and which cause changed most? For the three two-season climbs, the middle year shows which cause improved first; the four one-season climbs can't answer that from season data.

## Metric definitions

Shared definitions, used by every metric below:

- Season so far: the 2026 races that have rows in `race_result`, which is rounds 1 to 12 (last result 23 August 2026).
- Top three: the constructors in positions 1 to 3 of `race_constructor_standing` after the latest 2026 race with results. After round 12 that is Mercedes, Ferrari and McLaren. Haas is `constructor_id = 'haas'`.
- Start: a `race_result` row whose `position_text` is not DNQ, DNPQ, DNS, DNP or EX.
- Classified: a start whose `position_number` is not null.
- Top-three figure: pooled across all six top-three cars, so each start counts once. It is not an average of the three team averages.
- Points: per-start conversions use Grand Prix points, `COALESCE(race_result.points, 0)`. Each screen also shows the standings total (Grand Prix plus sprint, from `race_constructor_standing.points`) for the tie-out. After round 12 the two parts add up exactly: Haas 20 + 1 = 21, Mercedes 365 + 60 = 425, Ferrari 290 + 48 = 338 and McLaren 210 + 53 = 263.

| Metric | Question | Formula | Granularity | Filters | Source |
|---|---|---|---|---|---|
| Average qualifying position | 1 | mean of `position_number` | one row per group (Haas, top three) | season so far | `qualifying_result.position_number` |
| Q1 gap to fastest (s) | 1 | per race, the car's `q1_millis` minus the fastest `q1_millis` in that race, divided by 1,000; then the mean | one row per group | season so far, cars with a Q1 time | `qualifying_result.q1_millis` |
| Fastest race lap gap (s) | 1 | per race, the car's fastest race lap minus the fastest lap anyone set in that race, divided by 1,000; then the mean. One lap per driver per race, so tyres and traffic add noise; the screen says so | one row per group | season so far, cars with a recorded fastest lap | `fastest_lap.time_millis` |
| Average finishing position | 1 | mean of `position_number` | one row per group | season so far, classified starts | `race_result.position_number` |
| Average places gained | 1 | mean of `positions_gained` | one row per group | season so far, classified starts | `race_result.positions_gained` |
| Finishing rate | 1 | classified starts divided by starts | one row per group | season so far, starts | `race_result.position_number`, `race_result.position_text` |
| Expected points by grid slot | 2 | mean Grand Prix points of all starts (every team) from each grid position | one row per grid position | season so far, starts | `race_result.grid_position_number`, `race_result.points` |
| Points per start | 2 | Grand Prix points divided by starts | one row per group | season so far, starts | `race_result.points` |
| One-lap speed cost | 2 | top three's mean expected points from their grid slots, minus Haas's (11.95 minus 0.85 = 11.10 after round 12). Sensitivity check: building the grid-slot curve from 2025 and 2026 gives 11.02, and from 2022 to 2026 gives 10.61, so a few unusual 2026 races don't drive the result. The screen uses 2026 only | one row (Haas against the top three) | season so far, starts | expected points by grid slot |
| Finishing cost | 2 | (top three's finishing rate minus Haas's) times Haas's points per classified start ((63/69 minus 20/24) times 1.00 = 0.08 after round 12) | one row | season so far, starts | finishing rate, `race_result.points` |
| Race pace cost | 2 | the points-per-start gap minus one-lap speed cost minus finishing cost (11.70 minus 11.10 minus 0.08 = 0.53 after round 12, computed unrounded); labelled "race pace and everything else" because it holds whatever grid slot and finishing don't explain | one row | season so far, starts | points per start, the two costs above |
| Race entries | 3, 4 | starts plus rows with `position_text` DNS, so a failure that kept a car off the grid still counts | one row per group | season so far | `race_result.position_text` |
| Mechanical failure rate | 3 | entries not classified whose `reason_retired` is not null and not an incident reason, divided by race entries (Haas 3 of 24 = 12.5%, top three 6 of 72 = 8.3% after round 12) | one row per group | season so far, race entries | `race_result.reason_retired`, `race_result.position_number` |
| Incident rate | 3 | the same, for the incident reasons Accident, Collision, Collision damage and Car damaged | one row per group | season so far, race entries | `race_result.reason_retired` |
| Pit stop gap per stop (s) | 5 | per race, median Haas `time_millis` minus median top-three `time_millis`, divided by 1,000; then the mean across races (1.71 s slower over 12 races after round 12) | one row per race, plus the season mean | season so far, races where both groups made a stop | `pit_stop.time_millis`, `pit_stop.constructor_id` |
| Pit-lane time per race gap (s) | 6 | per race, mean total pit time per classified Haas car minus the same for top-three cars; then the mean across races; a classified car with no stops counts as 0 (0.14 s less for Haas over 11 races after round 12) | one row per race, plus the season mean | season so far, classified starts, races with a classified car in both groups | `pit_stop.time_millis`, `race_result.position_number` |
| Stops per classified car | 6 | stops divided by classified starts | one row per group | season so far, classified starts | `pit_stop`, `race_result.position_number` |
| Points lost to mechanical failures, per entry | 4 | sum of expected points by grid slot over each mechanical failure, divided by race entries; labelled an estimate | one row per group | season so far, race entries | expected points by grid slot, `race_result.grid_position_number` |
| Climb | 7 | a constructor in positions 5 to 8 of the final standings in year Y and 1 to 3 in year Y+1 or Y+2, counted once from the last midfield season (seven climbs: BMW Sauber 2006 to 2007, Red Bull 2008 to 2009, Mercedes 2012 to 2013, Williams 2012 to 2014, McLaren 2018 to 2020, Ferrari 2020 to 2021, McLaren 2022 to 2024) | one row per climb | 2006 to 2025 | `season_constructor_standing.position_number`, `season_constructor_standing.year` |
| Season measures | 8 | the question 1 and 3 definitions (Q1 gap, here as a percentage of the fastest Q1 lap so seasons with different calendars rank fairly; only the ranks are shown; average finishing position, finishing rate, mechanical failure rate) over a full season; pit stops as the team's median stop minus the field's median stop in each race, averaged over the season | one row per constructor per season | seasons in each climb window | `qualifying_result.q1_millis`, `race_result`, `pit_stop.time_millis` |
| Season rank on each measure | 8 | the team's rank among all teams that season on that measure, 1 = best | one row per constructor, season and measure | seasons in each climb window | season measures |
| Change in rank | 8 | rank in the last midfield season minus rank in the first top-three season. The measure that changed most is the largest improvement among the four causes (Q1 gap, finishing rate, mechanical failure rate, pit stops); ties mark every tied measure. Average finishing position is shown as the result but left out of "changed most", because a team that climbs finishes higher almost by definition | one row per climb and measure | the seven climbs | season rank on each measure |
| Improved first | 8 | for the three two-season climbs (Williams 2012 to 2014, McLaren 2018 to 2020, McLaren 2022 to 2024), the change in rank from the last midfield season to the middle year; the largest improvement among the four causes improved first, and if none improved, the screen says so | one row per two-season climb and measure | the three two-season climbs | season rank on each measure |

## Data sources

All tables are in the `public` schema of the `gridline` database, through `dashboard/db.py`. Each was confirmed with a read-only query on 30 November 2026.

| Table or view | Columns used | Used for |
|---|---|---|
| `race` | `id`, `year`, `round` | season filter, rounds run so far |
| `race_result` | `race_id`, `driver_id`, `constructor_id`, `position_number`, `position_text`, `points`, `grid_position_number`, `positions_gained`, `reason_retired` | starts, classified finishes, Grand Prix points, grid slots, retirements |
| `qualifying_result` | `race_id`, `constructor_id`, `position_number`, `q1_millis` | qualifying position, Q1 gap |
| `fastest_lap` | `race_id`, `constructor_id`, `time_millis` | fastest race lap gap |
| `pit_stop` | `race_id`, `driver_id`, `constructor_id`, `time_millis` | pit-lane time per stop and per race |
| `race_constructor_standing` | `race_id`, `constructor_id`, `position_number`, `points` | top three after the latest race, standings tie-out |
| `season_constructor_standing` | `year`, `constructor_id`, `position_number` | final standings for the climbs |
| `sprint_race_result` | `race_id`, `constructor_id`, `points` | tie-out check only (Grand Prix plus sprint equals standings) |

## Screens and interactions

Four screens, one per brief question, in the order Elena asked them.

1. Where the points go (framed questions 1 and 2). Haas against the top three on average qualifying position, Q1 gap to fastest, fastest race lap gap, average finishing position, average places gained and finishing rate. Putting the Q1 and race lap gaps side by side shows the car is slow over a race, not only in qualifying. Below that, one bar splits the points-per-start gap into one-lap speed, race pace and everything else, and finishing, with the standings totals beside it for the tie-out.
2. Reliability (framed questions 3 and 4). The mechanical failure rate and incident rate for Haas against the top three, each with its count, and the points lost to mechanical failures per entry, labelled an estimate.
3. Pit lane (framed questions 5 and 6). The per-stop gap for each race and its season mean, the per-race pit-lane time gap, and stops per classified car. A note says pit-lane time includes driving through the lane.
4. How teams climbed (framed questions 7 and 8). The seven climbs since 2006, each with its change in rank on the five measures and the cause that changed most marked. For the three two-season climbs, a middle-year column shows which cause improved first. A note says seven climbs show patterns rather than a formula, and 2026 brought a major rules reset.

Filters:

| Screen | Filter | Default |
|---|---|---|
| 1. Where the points go | "Through round" slider, from 1 to the latest 2026 round with results; the top three and the standings totals are read after that round, so they match the official standings for it | the latest round (12) |
| 2. Reliability | the same "Through round" slider | the latest round |
| 3. Pit lane | the same "Through round" slider | the latest round |
| 4. How teams climbed | climb dropdown: "All seven climbs" or one team and season | All seven climbs |

## Acceptance criteria

"The default view" means 2026 results through round 12, with each screen's filter at its default. Values are computed unrounded and compared to two decimal places.

- **AC-1** (question 1): Given the default view, when screen 1 loads, then the average qualifying position is 15.21 for Haas and 4.00 for the top three.
- **AC-2** (question 1): Given the default view, when screen 1 loads, then the Q1 gap to fastest is 1.25 s for Haas and 0.37 s for the top three.
- **AC-3** (question 1): Given the default view, when screen 1 loads, then the average finishing position in classified starts is 12.75 for Haas and 4.35 for the top three, and average places gained are 1.65 for Haas and -0.25 for the top three.
- **AC-4** (question 1): Given the default view, when screen 1 loads, then the finishing rate is 83.3% for Haas (20 of 24 starts) and 91.3% for the top three (63 of 69).
- **AC-5** (question 2): Given the default view, when screen 1 loads, then the points-per-start gap is 11.70, split into one-lap speed 11.10, race pace and everything else 0.53, and finishing 0.08, and the three parts add up to the gap within 0.01.
- **AC-6** (question 2): Given the default view, when screen 1 loads, then the standings totals are Haas 21, Mercedes 425, Ferrari 338 and McLaren 263, equal to `race_constructor_standing` after round 12.
- **AC-7** (question 2): Given any "Through round" value from 1 to 12, when screen 1 loads with that value, then the top three and their standings totals equal `race_constructor_standing` after that round.
- **AC-8** (question 3): Given the default view, when screen 2 loads, then the mechanical failure rate is 12.5% for Haas (3 of 24 entries) and 8.3% for the top three (6 of 72), and the incident rate is 4.2% for both (1 of 24 and 3 of 72).
- **AC-9** (question 3): Given the two McLaren cars that did not start round 2 with `reason_retired` Electrical, when screen 2 loads, then both count as mechanical failures among the top three's 72 entries.
- **AC-10** (question 4): Given the default view, when screen 2 loads, then the points lost to mechanical failures are 0.07 per entry for Haas and 0.86 for the top three, and the figure is labelled an estimate.
- **AC-11** (question 5): Given the default view, when screen 3 loads, then the per-stop gap shows one value for each of the 12 races, and its season mean is 1.71 s, with Haas slower.
- **AC-12** (question 5): Given the default view, when screen 3 loads, then it states that pit-lane time includes driving through the lane, not only the stop itself.
- **AC-13** (question 6): Given the default view, when screen 3 loads, then the per-race pit-lane time gap is 0.14 s over 11 races, with Haas losing less than the top three.
- **AC-14** (question 6): Given the default view, when screen 3 loads, then stops per classified car are 1.60 for Haas (32 stops in 20 classified starts) and 1.75 for the top three (110 in 63).
- **AC-15** (question 7): Given final standings from 2006 to 2025, when screen 4 loads in the default view, then it lists exactly seven climbs: BMW Sauber 2006 to 2007, Red Bull 2008 to 2009, Mercedes 2012 to 2013, Williams 2012 to 2014, McLaren 2018 to 2020, Ferrari 2020 to 2021 and McLaren 2022 to 2024.
- **AC-16** (question 7): Given Red Bull finished 5th in 2007, 7th in 2008 and 2nd in 2009, when screen 4 loads in the default view, then Red Bull appears once, as 2008 to 2009.
- **AC-17** (question 8): Given the Mercedes 2012 to 2013 climb, when it is selected in the climb dropdown, then its ranks are Q1 gap 8 to 1, average finishing position 5 to 2, finishing rate 10 to 2, mechanical failure rate 10 to 4 and pit stops 4 to 3, and finishing rate is marked as changed most.
- **AC-18** (question 8): Given the default view, when screen 4 loads, then the cause marked as changed most is: BMW Sauber Q1 gap, mechanical failure rate and pit stops (tied); Red Bull Q1 gap; Williams Q1 gap and finishing rate (tied); Mercedes finishing rate; McLaren 2018 to 2020 mechanical failure rate; Ferrari finishing rate; McLaren 2022 to 2024 mechanical failure rate.
- **AC-19** (question 8): Given the climb dropdown, when one climb is selected, then only that climb's ranks are shown, and when "All seven climbs" is selected, all seven are shown.
- **AC-20** (question 8): Given the default view, when screen 4 loads, then it states that seven climbs show patterns rather than a formula and that 2026 brought a major rules reset.
- **AC-21** (question 8): Given the three two-season climbs, when screen 4 shows the middle-year column, then the cause that improved first is Q1 gap for McLaren 2018 to 2020 (8th to 4th in 2019) and mechanical failure rate for McLaren 2022 to 2024 (5th to 1st in 2023), and for Williams 2012 to 2014 the screen states that no cause improved in 2013.
- **AC-22** (question 1): Given the default view, when screen 1 loads, then the fastest race lap gap is 2.51 s for Haas (23 laps) and 0.61 s for the top three (68 laps), and the screen states that it uses one lap per driver per race.

## Out of scope

1. A teammate comparison. Splitting each gap into car and driver doesn't change where the car budget goes.
2. Comparing Haas with the midfield average (positions 5 to 8) or with any team other than the top three. It's useful context but doesn't change the decision, so it's a candidate for Make it yours.
3. The cost of each fix. The database has no budget or spending data, so the dashboard ranks where Haas loses points and leaves the cost of closing each gap to Elena.
4. Forecasting the rest of 2026 or projecting final standings. Every figure is after the latest round with results.
5. Lap-by-lap race pace, tyre strategy and where a car was running when it retired. The database has no lap times, which is why race pace is a remainder and points lost is an estimate.
6. Separating pit crew time from driving through the pit lane. The data records pit-lane time only.
7. Sprint races as a source of measures. Sprint points appear only in the standings tie-out.
8. Climbs before 2006, or climbs outside "5th to 8th, then 1st to 3rd within two seasons". Brawn's 2009 title is one, since Honda finished 9th in 2008.
