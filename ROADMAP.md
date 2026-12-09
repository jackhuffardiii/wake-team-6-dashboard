# Roadmap

Phases in critical-path order: each one needs the one before it. Every task
is a GitHub Issue small enough to finish in one fresh session, with its
acceptance criteria and the tests that prove it.

| Phase | Goal | Issues |
|---|---|---|
| 1. Data connection | The app reads the team's database, locally and on Community Cloud | #15 |
| 2. Data layer | Every metric in the spec has a tested function in `dashboard/metrics.py` | #16, #17, #18, #19, #20, #21, #22 |
| 3. Views | Each stakeholder question has a screen section that answers it, built as `design.md` draws it | #23, #24, #25, #26, #56, #59 |
| 4. Filters | The interactions the spec lists work, and the numbers still reconcile | #27, #28, #57, #60, #61 |
| 5. Polish and deploy | The app follows every rule in `design.md`; `mockup.py` is gone; the live app link is in the README | #29, #30, #58, #62, #63, #64 |
| 6. Make it yours | The team makes the dashboard its own, starting from a cover page; every test still passes. | #31 |

## Critical path

Each task lists the Issues it waits on. The longest chain, which sets the finish date:
#15 connection → #16 groups → #18 points split → #19 reliability → #24 screen 2 → #27 slider → #29 polish → #30 final deploy → #31 Make it yours.

- #15 (connection and hello-world deploy) blocks everything.
- #16 (comparison groups) blocks every data task for screens 1 to 3: #17, #18, #19, #20.
- #18 blocks #19, because points lost to failures uses expected points by grid slot.
- #21 (climbs) needs only #15, so screen 4's data can run alongside screens 1 to 3; it blocks #22.
- #23 (screen 1) also sets up the four-screen navigation, so it blocks #24, #25 and #26.
- Filters wait on their screens: #27 on #23, #24, #25; #28 on #26.
- #29 waits on both filters; #30 on #29; #31 on #30.

Work that can run in parallel once #16 lands: #17, #18, #20 and the screen 4 chain (#21, #22).

| Issue | Task | Lead | Waits on |
|---|---|---|---|
| #15 | Connect the app to gridline and deploy the hello-world page | Simon | — |
| #16 | Data layer: comparison groups, standings tie-out and front-to-close-rivals gap | Simon | #15 |
| #17 | Data layer: one-lap speed, race pace and finishing by group (screen 1) | Jada | #16 |
| #18 | Data layer: points-per-start gap and its three parts (screen 1) | Simon | #16 |
| #19 | Data layer: reliability (screen 2) | Jada | #16, #18 |
| #20 | Data layer: pit lane (screen 3) | Simon | #16 |
| #21 | Data layer: climbs from 7th or lower to 5th or higher (screen 4) | Simon | #15 |
| #22 | Data layer: season ranks, what changed most and what improved first (screen 4) | Jada | #21 |
| #23 | Screen 1: Where the points go | Mariana | #16, #17, #18 |
| #24 | Screen 2: Reliability | Noah | #19, #23 |
| #25 | Screen 3: Pit lane | Noah | #20, #23 |
| #26 | Screen 4: How teams climbed | Mariana | #21, #22, #23 |
| #27 | "Through round" slider on screens 1 to 3 | Jack | #23, #24, #25 |
| #28 | Climb dropdown on screen 4 | Jada | #26 |
| #29 | Polish: every screen follows design.md, and mockup.py is gone | Mariana | #27, #28, #57, #60, #61 |
| #30 | Final deploy and live check | Jack | #29 |
| #31 | Make it yours: cover page and the team's own look | Mariana | #30 |

---

## Dashboard review

When the dashboard is finished, a Pitch Lead (or the Pitch Lead side-quest holder) runs the final review. Each fix
becomes a GitHub Issue labeled `phase-1` through `phase-6`, for the phase it
belongs to, and each review adds one line below.

- 2026-12-08: fixes in #56, #57, #58, #59, #60, #61, #62, #63, #64
