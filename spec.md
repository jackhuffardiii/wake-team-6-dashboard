# Spec

## Stakeholder and decision

The primary reader is Elena Varga, Deputy Team Principal of the Haas F1 Team (a fictional person; the team, season and figures are real). Elena will use the dashboard to build a recommendation to Team Principal Ayao Komatsu on where Haas's 2027 car development budget goes: one-lap speed, race pace, reliability, or the pit crew. Haas can't realistically fight the top teams in 2027, so the goal is to win the midfield and finish as the best team outside the top four. The dashboard compares Haas with three groups: its close rivals (the teams in 5th to 8th, the ones Haas has to beat), the wider midfield (every team outside the top four), and the top four, so the gap to the front stays in view. The board sets the budget on Thursday 3 September 2026 and is the second reader. It will check every figure against the official championship standings, and if one figure fails to tie out, it throws out the whole plan. Brief questions 1 to 3 compare Haas with the close rivals, the midfield and the top four; brief question 4 looks at teams that climbed from the back of the midfield to 5th or higher in the last twenty seasons.

## Framed questions

Brief question 1: how many points does each gap to our close rivals and the midfield cost us this season?

1. After round 12 of 2026, how does Haas compare with its close rivals and the wider midfield on one-lap speed, race pace and finishing, and how far are all three behind the top four? One-lap speed is average qualifying position and the gap to the fastest Q1 lap in each race, in seconds. Race pace is average finishing position in classified starts, average places gained or lost from the grid, and the gap to the fastest race lap in each race, in seconds. Finishing is the share of starts that end classified.
2. Converted to Grand Prix points per start, which of those three gaps to the close rivals and to the midfield costs Haas the most, and how wide is the front-to-close-rivals gap this season compared with earlier seasons?

Brief question 2: how many points do breakdowns cost us compared with our close rivals and the midfield?

3. After round 12 of 2026, what share of Haas's race entries ended in a mechanical failure, compared with the close rivals, the midfield and the top four? A mechanical failure is the car breaking (gearbox, brakes, hydraulics, engine and so on). Incidents (accidents, collisions, damage) are shown separately and don't count against reliability.
4. About how many Grand Prix points per entry did Haas's mechanical failures cost, compared with the close rivals', the midfield's and the top four's?

Brief question 3: how does our time in the pit lane compare with our close rivals' and the midfield's?

5. After round 12 of 2026, comparing teams within the same race, how many seconds longer or shorter is Haas's median pit stop than the close rivals', the midfield's and the top four's?
6. Counting only classified starts, how many seconds of total pit-lane time per race does Haas lose or gain compared with the close rivals, the midfield and the top four?

Brief question 4: when teams have climbed from the back of the midfield to 5th or higher in the last twenty seasons, what improved first, and by how much?

7. Between 2006 and 2025, which constructors finished 7th or lower in the constructor standing and then 5th or higher within the next two seasons? A team that was renamed is followed as one team. Each climb counts once, from the last season at 7th or lower before the team reached 5th or higher.
8. For each climb, from the last season at 7th or lower to the first season at 5th or higher, how much did the team's rank change on Q1 gap, average finishing position, finishing rate, mechanical failure rate and pit stops, and which cause changed most? For the two-season climbs, the middle year shows which cause improved first; the one-season climbs can't answer that from season data.

## Metric definitions

Shared definitions, used by every metric below:

- Season so far: the 2026 races that have rows in `race_result`, which is rounds 1 to 12 (last result 23 August 2026).
- Top four: the constructors in positions 1 to 4 of `race_constructor_standing` after the latest 2026 race with results. After round 12 that is Mercedes, Ferrari, McLaren and Red Bull. Haas is `constructor_id = 'haas'`.
- Close rivals: the constructors in positions 5 to 8 of `race_constructor_standing` after the same race, except Haas. After round 12 that is Racing Bulls, Alpine and Audi (Haas is 7th). If Haas is outside positions 5 to 8, the group has four teams.
- Midfield: every other constructor with a 2026 start outside the top four, except Haas. It includes the close rivals. After round 12 that is Racing Bulls, Alpine, Audi, Williams, Aston Martin and Cadillac.
- Start: a `race_result` row whose `position_text` is not DNQ, DNPQ, DNS, DNP or EX.
- Classified: a start whose `position_number` is not null.
- Group figure (close rivals, midfield, top four): pooled across all the group's cars, so each start counts once. It is not an average of the team averages.
- Points: per-start conversions use Grand Prix points, `COALESCE(race_result.points, 0)`. Each screen also shows the standings total (Grand Prix plus sprint, from `race_constructor_standing.points`) for every team in the four groups, for the tie-out. After round 12 the two parts add up exactly: Haas 20 + 1 = 21; close rivals Racing Bulls 62 + 4 = 66, Alpine 61 + 2 = 63 and Audi 16; the rest of the midfield Williams 11, Aston Martin 3 and Cadillac 0, with no sprint points; top four Mercedes 365 + 60 = 425, Ferrari 290 + 48 = 338, McLaren 210 + 53 = 263 and Red Bull 174 + 12 = 186.

| Metric | Question | Formula | Granularity | Filters | Source |
|---|---|---|---|---|---|
| Average qualifying position | 1 | mean of `position_number` | one row per group (Haas, close rivals, midfield, top four) | season so far | `qualifying_result.position_number` |
| Q1 gap to fastest (s) | 1 | per race, the car's `q1_millis` minus the fastest `q1_millis` in that race, divided by 1,000; then the mean | one row per group | season so far, cars with a Q1 time | `qualifying_result.q1_millis` |
| Fastest race lap gap (s) | 1 | per race, the car's fastest race lap minus the fastest lap anyone set in that race, divided by 1,000; then the mean. One lap per driver per race, so tyres and traffic add noise; the screen says so | one row per group | season so far, cars with a recorded fastest lap | `fastest_lap.time_millis` |
| Average finishing position | 1 | mean of `position_number` | one row per group | season so far, classified starts | `race_result.position_number` |
| Average places gained | 1 | mean of `positions_gained` | one row per group | season so far, classified starts | `race_result.positions_gained` |
| Finishing rate | 1 | classified starts divided by starts | one row per group | season so far, starts | `race_result.position_number`, `race_result.position_text` |
| Expected points by grid slot | 2 | mean Grand Prix points of all starts (every team) from each grid position | one row per grid position | season so far, starts | `race_result.grid_position_number`, `race_result.points` |
| Points per start | 2 | Grand Prix points divided by starts (Haas 0.83, close rivals 2.01, midfield 1.09, top four 11.17 after round 12) | one row per group | season so far, starts | `race_result.points` |
| Starting position cost | 2 | points per start Haas loses because of where it starts on the grid: the comparison group's mean expected points from their grid slots, minus Haas's, over starts that have a grid position (against the close rivals 2.26 minus 0.85 = 1.41, against the midfield 1.37 minus 0.85 = 0.51, against the top four 10.96 minus 0.85 = 10.11 after round 12). The top-four figure is shown for reference, beside the 10.34 points-per-start gap to the top four; only the close-rivals and midfield gaps are split. Sensitivity check, with the grid-slot curve built from 2025 and 2026 and from 2022 to 2026: against the close rivals 0.98 and 1.09, against the midfield 0.34 and 0.36. The 2026 figure is higher than the longer-run figures, so it leans on this season's curve. The screen uses 2026 only and shows this range in a note | one row per comparison group (Haas against the close rivals, the midfield and the top four) | season so far, starts | expected points by grid slot |
| Finishing cost | 2 | (the comparison group's finishing rate minus Haas's) times Haas's points per classified start (20 points over 20 classified starts, 1.00). Against the close rivals (64/69 minus 20/24) times 1.00 = 0.09; against the midfield (109/140 minus 20/24) times 1.00 = -0.05, so Haas finishes more often than the midfield | one row per comparison group | season so far, starts | finishing rate, `race_result.points` |
| Race pace cost | 2 | the points-per-start gap to the comparison group minus starting position cost minus finishing cost, computed unrounded: against the close rivals 1.18 minus 1.41 minus 0.09 = -0.32, against the midfield 0.26 minus 0.51 minus -0.05 = -0.20 after round 12. A negative part is where Haas is ahead of the group. Labelled "race pace and everything else" because it holds whatever grid slot and finishing don't explain. On the 2025 and 2026 curve it is 0.11 against the close rivals and -0.02 against the midfield; on the 2022 to 2026 curve it is 0.00 and -0.04 | one row per comparison group | season so far, starts | points per start, the two costs above |
| Front-to-close-rivals gap | 2 | for each season from 2006 to 2026, the average standings points of the teams in positions 1 to 4 divided by the average of positions 5 to 8; 2026 is read after round 12 (7.30 times, the 4th widest of 21 seasons, behind 2024 at 9.03, 2007 at 7.63 and 2011 at 7.43). It is a ratio, so the changing points scales across seasons don't distort it | one row per season | 2006 to 2026, rows with a `position_number` | `season_constructor_standing` for 2006 to 2025, `race_constructor_standing` for 2026 |
| Race entries | 3, 4 | starts plus rows with `position_text` DNS, so a failure that kept a car off the grid still counts | one row per group | season so far | `race_result.position_text` |
| Mechanical failure rate | 3 | entries not classified whose `reason_retired` is not null and not an incident reason, divided by race entries (Haas 3 of 24 = 12.5%, close rivals 7 of 72 = 9.7%, midfield 28 of 144 = 19.4%, top four 9 of 96 = 9.4% after round 12). Disqualifications with such a reason are included in mechanical failures | one row per group | season so far, race entries | `race_result.reason_retired`, `race_result.position_number` |
| Incident rate | 3 | the same, for the incident reasons Accident, Collision, Collision damage and Car damaged | one row per group | season so far, race entries | `race_result.reason_retired` |
| Pit stop gap per stop (s) | 5 | per race, median Haas `time_millis` minus the comparison group's median `time_millis`, divided by 1,000; then the mean across races; computed against the close rivals, the midfield and the top four (Haas 1.50 s slower than the close rivals, 1.30 s slower than the midfield and 1.88 s slower than the top four over 12 races after round 12) | one row per race and comparison group, plus the season mean | season so far, races where both groups made a stop | `pit_stop.time_millis`, `pit_stop.constructor_id` |
| Pit-lane time per race gap (s) | 6 | per race, mean total pit time per classified Haas car minus the same for the comparison group's cars; then the mean across races; a classified car with no stops counts as 0; computed against all three groups (Haas 4.50 s more than the close rivals, 0.05 s less than the midfield and 0.13 s more than the top four over 11 races after round 12; Haas had no classified car in round 12). It swings with how many stops each team's strategy needed, so the per-stop gap above is the steadier measure and the screen says so | one row per race and comparison group, plus the season mean | season so far, classified starts, races with a classified car in both groups | `pit_stop.time_millis`, `race_result.position_number` |
| Stops per classified car | 6 | stops made by classified cars divided by classified starts | one row per group | season so far, classified starts | `pit_stop`, `race_result.position_number` |
| Points lost to mechanical failures, per entry | 4 | sum of expected points by grid slot over each mechanical failure, divided by race entries; a failure with no grid position counts as 0 points lost (three midfield entries); labelled an estimate | one row per group | season so far, race entries | expected points by grid slot, `race_result.grid_position_number` |
| Climb | 7 | a team at 7th or lower in the final standings in year Y and 5th or higher in year Y+1 or Y+2, counted once from the last season at 7th or lower, with no season at 5th or higher in between. A renamed team is one team: each season's `constructor_id` is linked to the team it belongs to today using `constructor_chronology` (`other_constructor_id`, `year_from`, `year_to`), so Honda, Brawn and Mercedes are one team. Each climb is labelled with the names the team raced under in those seasons. A row without a `position_number` (Force India's excluded 2018 entry) is ignored (twelve climbs: Red Bull 2006 to 2007, Williams 2006 to 2007, Honda to Brawn 2008 to 2009, Red Bull 2008 to 2009, Renault 2009 to 2010, Williams 2013 to 2014, Renault 2016 to 2018, Haas 2017 to 2018, McLaren 2017 to 2019, Racing Point 2019 to 2020, Aston Martin 2022 to 2023 and Williams 2024 to 2025) | one row per climb | 2006 to 2025 | `season_constructor_standing.position_number`, `season_constructor_standing.year`, `constructor_chronology` |
| Season measures | 8 | the question 1 and 3 definitions (Q1 gap, here as a percentage of the fastest Q1 lap so seasons with different calendars rank fairly; only the ranks are shown; average finishing position, finishing rate, mechanical failure rate) over a full season; pit stops as the team's median stop minus the field's median stop in each race, averaged over the season | one row per team per season | seasons in each climb window | `qualifying_result.q1_millis`, `race_result`, `pit_stop.time_millis` |
| Season rank on each measure | 8 | the team's rank among all teams that season on that measure, 1 = best; tied teams share the better rank | one row per team, season and measure | seasons in each climb window | season measures |
| Change in rank | 8 | rank in the last season at 7th or lower minus rank in the first season at 5th or higher. The measure that changed most is the largest improvement among the four causes (Q1 gap, finishing rate, mechanical failure rate, pit stops); ties mark every tied measure. Average finishing position is shown as the result but left out of "changed most", because a team that climbs finishes higher almost by definition | one row per climb and measure | every climb | season rank on each measure |
| Improved first | 8 | for the two two-season climbs (Renault 2016 to 2018 and McLaren 2017 to 2019), the change in rank from the last season at 7th or lower to the middle year; the largest improvement among the four causes improved first, and if none improved, the screen says so | one row per two-season climb and measure | the two-season climbs | season rank on each measure |

## Data sources

All tables are in the `public` schema of the `gridline` database, through `dashboard/db.py`. Each was confirmed with a read-only query on 2 December 2026.

| Table or view | Columns used | Used for |
|---|---|---|
| `race` | `id`, `year`, `round` | season filter, rounds run so far |
| `race_result` | `race_id`, `driver_id`, `constructor_id`, `position_number`, `position_text`, `points`, `grid_position_number`, `positions_gained`, `reason_retired` | starts, classified finishes, Grand Prix points, grid slots, retirements |
| `qualifying_result` | `race_id`, `constructor_id`, `position_number`, `q1_millis` | qualifying position, Q1 gap |
| `fastest_lap` | `race_id`, `constructor_id`, `time_millis` | fastest race lap gap |
| `pit_stop` | `race_id`, `driver_id`, `constructor_id`, `time_millis` | pit-lane time per stop and per race |
| `race_constructor_standing` | `race_id`, `constructor_id`, `position_number`, `points` | top four, close rivals and midfield after the latest race, standings tie-out, the 2026 front-to-close-rivals gap |
| `season_constructor_standing` | `year`, `constructor_id`, `position_number`, `points` | final standings for the climbs and the front-to-close-rivals gap |
| `constructor_chronology` | `constructor_id`, `other_constructor_id`, `year_from`, `year_to` | following a renamed team as one team in the climbs |
| `sprint_race_result` | `race_id`, `constructor_id`, `points` | tie-out check only (Grand Prix plus sprint equals standings) |

## Screens and interactions

Four screens, one per brief question, in the order Elena asked them. On screens 1 to 3 the close rivals are the main comparison, the midfield gives context, and the top four sits beside them as the reference.

1. Where the points go (framed questions 1 and 2). Haas against the close rivals, the midfield and the top four on average qualifying position, Q1 gap to fastest, fastest race lap gap, average finishing position, average places gained and finishing rate. Putting the Q1 and race lap gaps side by side shows whether the car is slow over a race or only in qualifying. Below that, one bar splits the points-per-start gap to the close rivals into starting position (one-lap speed), race pace and everything else, and finishing, with a second bar for the midfield. Beside them, the starting position cost against the top four and the points-per-start gap to the top four show how far the front is, with the standings totals beside it for the tie-out. A note under the bars gives the range of the starting position cost across the three grid-slot curves, and that race pace and everything else changes with it. One line says how wide the front-to-close-rivals gap is in 2026 compared with the 20 seasons before it.
2. Reliability (framed questions 3 and 4). The mechanical failure rate and incident rate for Haas, the close rivals, the midfield and the top four, each with its count, and the points lost to mechanical failures per entry, labelled an estimate.
3. Pit lane (framed questions 5 and 6). The per-stop gap for each race and its season mean, against the close rivals, the midfield and the top four, the per-race pit-lane time gap, and stops per classified car. A note says pit-lane time includes driving through the lane, and another that the per-race time gap swings with each team's number of stops.
4. How teams climbed (framed questions 7 and 8). The climbs since 2006 from 7th or lower to 5th or higher, each with its change in rank on the five measures and the cause that changed most marked. For the two-season climbs, a middle-year column shows which cause improved first. A note says twelve climbs show patterns rather than a formula, and 2026 brought a major rules reset.

Filters:

| Screen | Filter | Default |
|---|---|---|
| 1. Where the points go | "Through round" slider, from 1 to the latest 2026 round with results; the top four, the close rivals, the midfield and the standings totals are read after that round, so they match the official standings for it | the latest round (12) |
| 2. Reliability | the same "Through round" slider | the latest round |
| 3. Pit lane | the same "Through round" slider | the latest round |
| 4. How teams climbed | climb dropdown: "All climbs" or one team and season | All climbs |

## Acceptance criteria

"The default view" means 2026 results through round 12, with each screen's filter at its default. Values are computed unrounded and compared to two decimal places.

- **AC-1** (question 1): Given the default view, when screen 1 loads, then the average qualifying position is 15.21 for Haas, 11.81 for the close rivals, 15.21 for the midfield and 4.53 for the top four.
- **AC-2** (question 1): Given the default view, when screen 1 loads, then the Q1 gap to fastest is 1.25 s for Haas, 0.95 s for the close rivals, 1.54 s for the midfield and 0.39 s for the top four.
- **AC-3** (question 1): Given the default view, when screen 1 loads, then the average finishing position in classified starts is 12.75 for Haas, 10.22 for the close rivals, 12.19 for the midfield and 4.78 for the top four, and average places gained are 1.65, 1.58, 2.20 and 0.16.
- **AC-4** (question 1): Given the default view, when screen 1 loads, then the finishing rate is 83.3% for Haas (20 of 24 starts), 92.8% for the close rivals (64 of 69), 77.9% for the midfield (109 of 140) and 88.2% for the top four (82 of 93).
- **AC-5** (question 2): Given the default view, when screen 1 loads, then the points-per-start gap to the close rivals is 1.18, split into starting position (one-lap speed) 1.41, race pace and everything else -0.32, and finishing 0.09; the gap to the midfield is 0.26, split into 0.51, -0.20 and -0.05; each set of three parts adds up to its gap within 0.01. The starting position cost against the top four is 10.11, beside a points-per-start gap to the top four of 10.34.
- **AC-6** (question 2): Given the default view, when screen 1 loads, then the standings totals for Haas, every close-rival, midfield and top-four team equal `race_constructor_standing` after round 12: Haas 21; Racing Bulls 66, Alpine 63 and Audi 16; Williams 11, Aston Martin 3 and Cadillac 0; Mercedes 425, Ferrari 338, McLaren 263 and Red Bull 186.
- **AC-7** (question 2): Given any "Through round" value from 1 to 12, when screen 1 loads with that value, then the top four, the close rivals, the midfield and their standings totals equal `race_constructor_standing` after that round.
- **AC-8** (question 3): Given the default view, when screen 2 loads, then the mechanical failure rate is 12.5% for Haas (3 of 24 entries), 9.7% for the close rivals (7 of 72), 19.4% for the midfield (28 of 144) and 9.4% for the top four (9 of 96), and the incident rate is 4.2% (1 of 24), 1.4% (1 of 72), 3.5% (5 of 144) and 5.2% (5 of 96).
- **AC-9** (question 3): Given the two McLaren cars that did not start round 2 with `reason_retired` Electrical, when screen 2 loads, then both count as mechanical failures among the top four's entries.
- **AC-10** (question 4): Given the default view, when screen 2 loads, then the points lost to mechanical failures are 0.07 per entry for Haas, 0.19 for the close rivals, 0.15 for the midfield and 0.92 for the top four, and the figure is labelled an estimate.
- **AC-11** (question 5): Given the default view, when screen 3 loads, then the per-stop gap shows one value for each race against each comparison group, and its season mean is 1.50 s against the close rivals, 1.30 s against the midfield and 1.88 s against the top four, with Haas slower than all three.
- **AC-12** (question 5): Given the default view, when screen 3 loads, then it states that pit-lane time includes driving through the lane, not only the stop itself.
- **AC-13** (question 6): Given the default view, when screen 3 loads, then the per-race pit-lane time gap is 4.50 s over 11 races against the close rivals, with Haas losing more, 0.05 s over 11 races against the midfield, with Haas losing less, and 0.13 s over 11 races against the top four, with Haas losing more.
- **AC-14** (question 6): Given the default view, when screen 3 loads, then stops per classified car are 1.60 for Haas (32 stops in 20 classified starts), 1.55 for the close rivals (99 in 64), 1.65 for the midfield (180 in 109) and 1.76 for the top four (144 in 82).
- **AC-15** (question 7): Given final standings from 2006 to 2025, when screen 4 loads in the default view, then it lists exactly these twelve climbs: Red Bull 2006 to 2007, Williams 2006 to 2007, Honda to Brawn 2008 to 2009, Red Bull 2008 to 2009, Renault 2009 to 2010, Williams 2013 to 2014, Renault 2016 to 2018, Haas 2017 to 2018, McLaren 2017 to 2019, Racing Point 2019 to 2020, Aston Martin 2022 to 2023 and Williams 2024 to 2025.
- **AC-16** (question 7): Given Williams finished 8th in 2012, 9th in 2013 and 3rd in 2014, when screen 4 loads in the default view, then that climb appears once, as 2013 to 2014.
- **AC-17** (question 8): Given the Haas 2017 to 2018 climb, when it is selected in the climb dropdown, then its ranks are Q1 gap 9 to 4, average finishing position 8 to 6, finishing rate 5 to 6, mechanical failure rate 6 to 4 and pit stops 8 to 10, and Q1 gap is marked as changed most.
- **AC-18** (question 8): Given the default view, when screen 4 loads, then the cause marked as changed most is: Red Bull 2006 to 2007 pit stops; Williams 2006 to 2007 finishing rate; Honda to Brawn Q1 gap; Red Bull 2008 to 2009 Q1 gap; Renault 2009 to 2010 Q1 gap and pit stops (tied); Williams 2013 to 2014 Q1 gap; Renault 2016 to 2018 Q1 gap and finishing rate (tied); Haas Q1 gap; McLaren finishing rate; Racing Point Q1 gap; Aston Martin Q1 gap; Williams 2024 to 2025 mechanical failure rate.
- **AC-19** (question 8): Given the climb dropdown, when one climb is selected, then only that climb's ranks are shown, and when "All climbs" is selected, every climb is shown.
- **AC-20** (question 8): Given the default view, when screen 4 loads, then it states that twelve climbs show patterns rather than a formula and that 2026 brought a major rules reset.
- **AC-21** (question 8): Given the two-season climbs, when screen 4 shows the middle-year column, then the cause that improved first is Q1 gap for Renault 2016 to 2018 (9th to 6th in 2017) and finishing rate for McLaren 2017 to 2019 (10th to 4th in 2018).
- **AC-22** (question 1): Given the default view, when screen 1 loads, then the fastest race lap gap is 2.51 s for Haas (23 laps), 1.90 s for the close rivals (69 laps), 2.69 s for the midfield (139 laps) and 0.72 s for the top four (90 laps), and the screen states that it uses one lap per driver per race.
- **AC-23** (question 7): Given Honda finished 9th in 2008 and the same team finished 1st in 2009 as Brawn, when screen 4 loads in the default view, then the two seasons appear as one climb, Honda to Brawn 2008 to 2009, with both seasons' measures taken from the one team.
- **AC-24** (question 2): Given the default view, when screen 1 loads, then a note gives the starting position cost against the close rivals as 1.41 on the 2026 curve, 0.98 on the 2025 and 2026 curve and 1.09 on the 2022 to 2026 curve, and the race pace and everything else part as -0.32, 0.11 and 0.00.
- **AC-25** (question 2): Given the default view, when screen 1 loads, then it states that the front-to-close-rivals gap is 7.30 times in 2026 after round 12, the 4th widest of the 21 seasons from 2006 to 2026, behind 2024 (9.03), 2007 (7.63) and 2011 (7.43).
- **AC-26** (question 6): Given the default view, when screen 3 loads, then it states that the per-race pit-lane time gap swings with each team's number of stops.

## Out of scope

1. A teammate comparison. Splitting each gap into car and driver doesn't change where the car budget goes.
2. The cost of each fix. The database has no budget or spending data, so the dashboard ranks where Haas loses points and leaves the cost of closing each gap to Elena.
3. Forecasting the rest of 2026 or projecting final standings. Every figure is after the latest round with results.
4. Lap-by-lap race pace, tyre strategy and where a car was running when it retired. The database has no lap times, which is why race pace is a remainder and points lost is an estimate.
5. Separating pit crew time from driving through the pit lane. The data records pit-lane time only.
6. Sprint races as a source of measures. Sprint points appear only in the standings tie-out.
7. Climbs before 2006, or climbs outside "7th or lower, then 5th or higher within two seasons".
8. A year-by-year trend screen for the front-to-close-rivals gap. The gap bounces between about 3 and 9 times from season to season with no steady direction, so the dashboard shows the 2026 ranking only.
