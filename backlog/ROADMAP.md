# Roadmap

## Goals

- Keep improving the app for all games (Yamb, Squash, Sjoelen), and possibly add more games later.
- Good UX (fast, responsive, simple for non-technical users, works on a phone) and a maintainable codebase (small modules, little duplication, good tests).
- **Make it secure:** anyone can view, but only people who should be allowed to can record, edit or delete data.

## Priorities

1. **Safety first:** no data loss, and minimal downtime (a PythonAnywhere reload takes seconds; always back up the DB before a deploy that migrates).
2. Then user experience.
3. Then code cleanliness.

There are no deadlines; this is a hobby project worked on in bursts. The app stays on PythonAnywhere (SQLite, no background workers), and that shapes the ideas below.

## At a glance

The work is grouped into **epics**: one per area of the app. Each item belongs to exactly one epic (its file says which). The first step of each epic is small, so any epic can be started without more planning.

| Epic | What it's about | Open items | First step |
|---|---|---|---|
| [Accounts and players](#accounts-and-players) | Finish the shared player list and let people get their own login | 3 | `shared-004b` PR 4 (in progress) |
| [Security](#security) | A full audit, then fix what it finds; who may change what | 4 | `shared-015` security audit |
| [Score entry and correct numbers](#score-entry-and-correct-numbers) | Entering scores without traps; every page agrees on the numbers | 7 | `yamb-004` duplicate game on edit |
| [Look and feel (UX/UI)](#look-and-feel-uxui) | Clear routes through the app and a modern look | 3 | `shared-016` review how people move through the app |
| [Mobile](#mobile) | Every page works well on a phone | 1 | `shared-018` step 1: home page fits a phone |
| [Performance](#performance) | Faster pages, starting with statistics | 2 | `shared-019` measure every page |
| [Statistics](#statistics) | More interactive, consistent statistics | 2 | `shared-020` step 1: what should the pages answer? |
| [Personal dashboard](#personal-dashboard) | One page per player with everything they did | 1 | `shared-005` step 1: a "My games" page |
| [Play Yamb in the app](#play-yamb-in-the-app) | Play Yamb without real dice | 1 | `yamb-007` step 1: dice roller |
| [Code quality](#code-quality) | Smaller modules and cleaner code | 2 | `shared-001` finish splitting the Squash views |

**Order:** the order of the epics is still to be agreed with the owner. Until then the only item in progress is `shared-004b`.

## Now

1. [`shared-004b`](to-do/shared-004b-unified-player-model.md): Unified player model (PRs 1–3 merged; PR 4, removing the old player tables, is left)

## Epics

### Accounts and players

- [`shared-004b`](to-do/shared-004b-unified-player-model.md): Unified player model: PR 4 left (remove the old tables once PR 2 has run fine in production)
- [`shared-004d`](to-do/shared-004d-invite-registration.md): Request a login and register by invite
- [`shared-013`](to-do/shared-013-player-names-ignore-extra-spaces-everywhere.md): Player names ignore extra spaces everywhere, including Django admin and the database

### Security

- [`shared-015`](to-do/shared-015-security-audit.md): **Thorough security audit** (the plan: 11 areas, from permissions to backups; every finding becomes an item here)
- [`shared-004c`](to-do/shared-004c-ownership-permissions.md): Only change games you took part in (admins can change everything)
- [`shared-012`](to-do/shared-012-pin-chart-libraries.md): Pin the chart libraries the statistics pages load
- [`squash-005`](to-do/squash-005-unused-analysis-template.md): Remove (or make safe) the unused Squash analysis template

### Score entry and correct numbers

- [`yamb-004`](to-do/yamb-004-edit-scoresheet-creates-duplicate-game.md): Editing a scoresheet records the game a second time (small fix on its own first)
- [`shared-014`](to-do/shared-014-deleted-new-rows-block-saving.md): A row added with "+ Add" and then deleted can block saving
- [`sjoelen-002`](to-do/sjoelen-002-blank-rounds-in-leaderboard.md): Blank rounds give inconsistent leaderboard numbers
- [`squash-004`](to-do/squash-004-second-session-same-date.md): Allow more than one Squash session on the same day
- [`yamb-002`](to-do/yamb-002-submit-from-scoresheet.md): Submit a game straight from the scoresheet (builds the scoresheet ↔ recorded game link)
- [`yamb-005`](to-do/yamb-005-delete-scoresheet-leaves-recorded-game.md): Deleting a scoresheet leaves its recorded game behind (with yamb-002)
- [`shared-008`](to-do/shared-008-score-entry-overhaul.md): The bigger overhaul of score entry (scope still to agree; **remind the owner** when the accounts work is done)

### Look and feel (UX/UI)

- [`shared-016`](to-do/shared-016-user-journeys-and-navigation.md): Review how people move through the app (includes pages you can only reach by typing the URL)
- [`yamb-006`](to-do/yamb-006-dashboard-reads-other-data.md): The Yamb dashboard: keep it (linked, same numbers as the leaderboard) or remove it
- [`shared-017`](to-do/shared-017-modern-look.md): Give the app a modern look (after shared-016; no build step)

### Mobile

- [`shared-018`](to-do/shared-018-mobile-friendly-pages.md): Make every page work well on a phone (step 1, the home page, ships on its own; the rest goes with shared-017)

### Performance

- [`shared-019`](to-do/shared-019-measure-page-speed.md): Measure how fast each page is
- [`shared-003`](to-do/shared-003-improve-statistics-speed.md): Make the statistics pages fast, with instant toggles

### Statistics

- [`shared-020`](to-do/shared-020-interactive-statistics.md): Revamp the statistics pages (interactive filters, one style for all games; after Performance)
- [`shared-002`](to-do/shared-002-games-over-time-ytd.md): Year-to-date "games over time" graphs (part of shared-020)

### Personal dashboard

- [`shared-005`](to-do/shared-005-create-user-page.md): A personal page per player, inspired by the Lichess 4545 player page (split into 3 steps; see its Notes)

### Play Yamb in the app

- [`yamb-007`](to-do/yamb-007-play-yamb-in-the-app.md): Play Yamb inside the app: dice roller → solo game → recorded automatically (needs yamb-002) → maybe pass and play

### Code quality

- [`shared-001`](to-do/shared-001-refactor-python-code.md): Finish splitting the views (squash → yamb → sjoelen, one PR per app)
- [`shared-011`](to-do/shared-011-chart-data-without-json-dumps.md): Statistics views pass chart data as plain data (could fold into shared-001)

### Not in an epic

- **Wedding board:** no open items. It's private and separate from the games; the security audit (shared-015, area 3) still checks it.

## How the epics depend on each other

- **Security** first fixes what the audit finds; `shared-004c` needs `shared-004b` finished.
- **Look and feel** comes before most of **Mobile** and the **Statistics** revamp, so styles are written once.
- **Performance** (measure, then fix) comes before the **Statistics** revamp.
- **Play Yamb** step 3 and the **Personal dashboard** build on the scoresheet ↔ recorded game link (`yamb-002`) and on linked players (`shared-004b`).
- **Code quality** runs alongside: split a game's views just before that game's statistics are reworked.

## Done

- [`shared-009`](done/shared-009-demo-data-for-local-testing.md): Demo data for a fresh local database (`load_demo_data`; see `docs/LOCAL_DEMO_DATA.md`)
- [`shared-010`](done/shared-010-safe-player-names-in-statistics-charts.md): Player names can't break or take over the statistics charts
- [`yamb-003`](done/yamb-003-investigate-game-vs-scoresheet-model-overlap.md): Yamb Game vs Scoresheet investigation (report: [`docs/yamb-game-vs-scoresheet.md`](../docs/yamb-game-vs-scoresheet.md))
- [`shared-006`](done/shared-006-test-safety-net.md): Test safety net (route, data-rule and admin tests, plus the URL registry)
- [`squash-003`](done/squash-003-incomplete-set-detection.md): Incomplete-set detection (win by 2, manual tick, existing sets re-checked)
- [`shared-007`](done/shared-007-production-hardening.md): Production settings hardening (secret key required, HTTPS-only cookies, HSTS)
- [`shared-004a`](done/shared-004a-login-and-write-protection.md): Login page; every add, edit and delete needs a login
