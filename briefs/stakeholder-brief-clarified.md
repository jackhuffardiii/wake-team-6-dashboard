# Stakeholder brief, clarified

**From:** Elena Varga, Team Principal, Halcyon Racing
**Original:** [`stakeholder-email.md`](stakeholder-email.md) (kept unchanged)
**Decision:** where Halcyon's 2027 car development budget goes, set at the board meeting on Thursday 3 September 2026.
**Bar for every figure:** it must tie out to the official championship standings.

Everything marked **Proposed** is our reading of the email, not something Elena said. Each one needs her OK or the Spec Lead's before `/dashkit:spec`.

---

## Definitions used in all four questions

| Term | Proposed meaning |
|---|---|
| Top teams | Constructors in positions 1–3 of the 2026 constructor standings after the latest race with results |
| Midfield | Constructors in positions 5–8 of the same standings (after round 12: Racing Bulls, Alpine, Haas, Audi) |
| Position 4 | Reported on its own, in neither group. After round 12 this is Red Bull on 186 points, far closer to 3rd (McLaren, 263) than to 5th (Racing Bulls, 66), so putting it in the midfield would make the midfield look stronger than it is |
| Halcyon ("we") | Halcyon is not in the database. We compare the top group with the midfield average and use that as Halcyon's benchmark |
| This season | 2026 through round 12 (last result 23 Aug 2026). The other 11 rounds have not been run, and every 2026 figure says "after round 12" |
| Official standings | `season_constructor_standing` for completed seasons, and the standings after round 12 for 2026 |

---

## 1. Which gap is biggest: one-lap speed, race pace, or finishing?

**Original:** What separates the top teams from the midfield this season: speed over one lap, pace over a full race, or simply finishing?

**Clarified:** In 2026 so far, how far behind the top teams is the midfield on each of three measures, and how many championship points per race does each gap cost?

- **One-lap speed:** average qualifying position, plus the gap to pole as a percentage of pole time.
- **Race pace:** average finishing position in races where the car was classified, plus positions gained or lost from the grid.
- **Finishing:** the share of starts that end classified.
- **Comparison:** convert each gap into points per race so the three can be ranked on one scale. That ranking answers the question.
- **Proposed addition:** a teammate comparison inside each team, to show how much of each gap is the car and how much is the drivers.

## 2. Do the top teams lose much to breakdowns?

**Original:** Do the top teams lose much to breakdowns, or have they made reliability a non-issue?

**Clarified:** In 2026 so far, what share of starts ends in a **mechanical** retirement for the top teams compared with the midfield, and roughly how many points did those retirements cost?

- Retirements are split into **mechanical** (engine, gearbox, hydraulics and so on) and **incident** (collision, spin, driver error). Only the mechanical ones count as reliability spend. Both are shown.
- Starts leave out entries that never started (DNQ, DNPQ, DNS, DNP, EX).
- Points lost: estimated from where the car was running or where it started. **Proposed**, and labelled as an estimate on screen.

## 3. How much of the advantage is won in the pit lane?

**Original:** How much of the front-runners' advantage is won in the pit lane?

**Clarified:** In 2026 so far, how much quicker are the top teams' pit stops than the midfield's, comparing teams within the same race, and how does that compare with the size of the gaps in question 1?

- The data records pit-lane time, which includes driving through the lane, not just the time the crew takes. Comparing within the same race cancels out differences between circuits, but crew speed can't be fully separated from it. The screen says so.
- Answer in seconds per race and set it beside the question 1 gaps, so the board can see whether "fix the pit crew first" is worth it.

## 4. When midfield teams climbed to the front, what improved first?

**Original:** When teams have climbed from the midfield to the front in the last twenty seasons, what improved first?

**Clarified:** Between 2006 and 2025, when a constructor moved from positions 5–8 to positions 1–3 within two seasons, which of the question 1 measures (one-lap speed, race pace, finishing) improved first, and which pit-stop or reliability measures changed alongside them?

- **Climb (Proposed):** finishing positions 5–8 in one season and 1–3 in one of the next two.
- Measures are positions and shares, not raw points or lap times, because the points scale changed in 2010 and the qualifying format changed in 2006.
- Expect only a handful of climbs. Results are shown as individual team stories, not as a proven formula.
- **Risk:** 2026 brought a major rules reset, so a path that worked before 2026 may not repeat.

---

## Open questions for Elena

1. Are top = positions 1–3 and midfield = positions 5–8 the right groups, with 4th (Red Bull this year) reported on its own?
2. Should 2026 figures use rounds 1–12 only, or does she want the 2025 full season alongside for context?
3. For question 4, is "within two seasons" the right window for a climb?
