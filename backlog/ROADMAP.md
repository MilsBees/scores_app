# Roadmap

## Goals

- Keep improving the app for all games (Yamb, Squash, Sjoelen), and possibly add more games later.
- Good UX (fast, responsive, simple for non-technical users) and a maintainable codebase (small modules, little duplication, good tests).
- **Make it secure:** anyone can view, but only people who should be allowed to can record, edit or delete data.

## Priorities

1. **Safety first:** no data loss, and minimal downtime (a PythonAnywhere reload takes seconds; always back up the DB before a deploy that migrates).
2. Then user experience.
3. Then code cleanliness.

There are no deadlines; this is a hobby project worked on in bursts.

## Now

1. [`shared-004b`](to-do/shared-004b-unified-player-model.md): Unified player model (4 PRs, each deployed on its own; see the item)

## Next

2. [`shared-004c`](to-do/shared-004c-ownership-permissions.md): Ownership-based edit and delete permissions
3. [`shared-004d`](to-do/shared-004d-invite-registration.md): Request login and invite registration
4. [`shared-001`](to-do/shared-001-refactor-python-code.md): Finish splitting the views (squash → yamb → sjoelen, one PR per app)
5. [`shared-008`](to-do/shared-008-score-entry-overhaul.md): Overhaul of the app and score entry, after accounts (scope still to agree; **remind the owner** when 004d is done)

## Later

- [`shared-010`](to-do/shared-010-safe-player-names-in-statistics-charts.md): Safe player names in the statistics charts (security; found 2026-12-08, owner to place it)
- [`yamb-004`](to-do/yamb-004-edit-scoresheet-creates-duplicate-game.md): Editing a scoresheet records the game a second time (bug; **remind the owner** about shared-008 before starting)
- [`shared-012`](to-do/shared-012-pin-chart-libraries.md): Pin the chart libraries on the statistics pages (security; found 2026-12-10, owner to place it)
- [`squash-005`](to-do/squash-005-unused-analysis-template.md): Remove (or make safe) the unused Squash analysis template (security; found 2026-12-10, owner to place it)
- [`shared-011`](to-do/shared-011-chart-data-without-json-dumps.md): Statistics views pass chart data as plain data (cleanup after PR #8; owner to place it)
- [`shared-009`](to-do/shared-009-demo-data-for-local-testing.md): Demo data to fill a fresh local database for testing (after shared-004b)
- [`yamb-004`](to-do/yamb-004-edit-scoresheet-creates-duplicate-game.md): Editing a scoresheet records the game a second time (bug; yamb-003 recommends a small fix on its own, not folded into shared-008; owner to place)
- [`squash-004`](to-do/squash-004-second-session-same-date.md): Allow more than one session on the same day (morning + afternoon)
- [`sjoelen-002`](to-do/sjoelen-002-blank-rounds-in-leaderboard.md): Blank rounds give inconsistent leaderboard numbers
- [`shared-003`](to-do/shared-003-improve-statistics-speed.md): Statistics speed and instant toggles
- [`yamb-002`](to-do/yamb-002-submit-from-scoresheet.md): Submit a game straight from the scoresheet (yamb-003: this is where the scoresheet ↔ recorded game link gets built; after shared-004b)
- [`yamb-005`](to-do/yamb-005-delete-scoresheet-leaves-recorded-game.md): Deleting a scoresheet leaves its recorded game behind (found in yamb-003; best done with yamb-002)
- [`yamb-006`](to-do/yamb-006-dashboard-reads-other-data.md): Yamb dashboard page shows different numbers from the leaderboard (found in yamb-003; owner to decide keep or remove)
- [`shared-002`](to-do/shared-002-games-over-time-ytd.md): YTD "games over time" graphs
- [`shared-005`](to-do/shared-005-create-user-page.md): User profile page (needs shared-004)

## Why this order

Security is the main goal, so it comes first. The tests come before it so the auth change can be proven not to break anything, and so there's one test that checks *every* write URL rejects anonymous users. The login requirement (004a) is a small change in each view and doesn't wait for the bigger player-model migration or the views refactor.

## Done

- [`shared-009`](done/shared-009-demo-data-for-local-testing.md): Demo data for a fresh local database (`load_demo_data`; see `docs/LOCAL_DEMO_DATA.md`)
- [`shared-010`](done/shared-010-safe-player-names-in-statistics-charts.md): Player names can't break or take over the statistics charts
- [`yamb-003`](done/yamb-003-investigate-game-vs-scoresheet-model-overlap.md): Yamb Game vs Scoresheet investigation (report: [`docs/yamb-game-vs-scoresheet.md`](../docs/yamb-game-vs-scoresheet.md))
- [`shared-006`](done/shared-006-test-safety-net.md): Test safety net (route, data-rule and admin tests, plus the URL registry)
- [`squash-003`](done/squash-003-incomplete-set-detection.md): Incomplete-set detection (win by 2, manual tick, existing sets re-checked)
- [`shared-007`](done/shared-007-production-hardening.md): Production settings hardening (secret key required, HTTPS-only cookies, HSTS)
- [`shared-004a`](done/shared-004a-login-and-write-protection.md): Login page; every add, edit and delete needs a login
