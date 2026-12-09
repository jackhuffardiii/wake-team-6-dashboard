# Where should Haas spend its 2027 car budget?

BAN 6020, Team 6: Jack Huffard, Simon Malone, Mariana Pestana, Jada Douthit
and Noah Linden.

**Live app:** https://team-6-dashboard.streamlit.app/

A Streamlit dashboard for Elena Varga, Deputy Team Principal of the Haas F1
Team (a fictional reader; the team, season and figures are real). It helps her
recommend where Haas puts its 2027 development budget: qualifying speed, race
pace, reliability or the pit crew. Every figure comes from the `gridline`
database on the course PostgreSQL server and ties out to the official
constructor standings.

## What it shows

The app opens on **Home**, a cover page with the question, the three numbers
that answer it, and Elena's brief one click away. Then five screens, in order
of points at stake:

1. **Where the points go:** the gap to the close rivals in four parts, and the
   six teams that have climbed from 7th or 8th to 4th or 5th since 2006.
2. **Qualifying speed:** the starting grid, the Q1 gap by group, and which
   cause changed most in the twelve climbs.
3. **Race pace:** the one part of the gap that runs in Haas's favor.
4. **Reliability:** why breakdowns cost Haas little today, and what they would
   cost from further up the grid.
5. **Pit lane:** Haas's stops against each group, race by race.

The **Through round** slider in the sidebar re-reads every figure on the five
screens, and the groups, after any round of the 2026 season.

## Run it on your laptop

```bash
conda create -n dashboard python=3.12 -y
conda activate dashboard
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then fill in the class password
streamlit run streamlit_app.py
```

## Test it

```bash
pytest
```

The connection tests run anywhere. The database tests skip until
`.streamlit/secrets.toml` exists.

## Deploy it on Streamlit Community Cloud

This was done once, during the roadmap's hello-world deploy task (#15).

1. At [share.streamlit.io](https://share.streamlit.io), **Create app** → **Deploy a public app from GitHub**.
2. Pick this repository, branch `main`, main file `streamlit_app.py`.
3. **Advanced settings:** Python 3.12, and paste the contents of your `secrets.toml` into **Secrets**.
4. Deploy, then paste the app's link at the top of this README.

After that, every merge to `main` redeploys the app.

## What is where

| Path | What it is |
|---|---|
| `streamlit_app.py` | The page menu and the "Through round" slider |
| `views/` | One file per screen, Home (`screen_cover.py`) included |
| `dashboard/db.py` | Every connection setting, and why |
| `dashboard/metrics.py` | One function per figure on screen |
| `dashboard/charts.py` | Headlines, number tiles, and charts in the house style |
| `.streamlit/config.toml` | The app's colors and font |
| `tools/progress.py` | The two-line progress tracker the skills show |
| `tests/` | The tests; `test_connection.py` proves the app reads your database |
| `briefs/stakeholder-email.md` | Elena's brief: one person, one decision, four business questions |
| `spec.md` | What to build (written with `/dashkit:spec`) |
| `design.md` | Each screen as drawn, and the style rules (screens drawn with `/dashkit:design`) |
| `ROADMAP.md` | Phases and critical path (written with `/dashkit:roadmap`) |
| `ROLES.md` | Who owns what |
| `CLAUDE.md` | What Claude Code reads at the start of every session |
