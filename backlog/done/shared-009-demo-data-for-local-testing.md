# Demo data for local testing

### Who
- The owner, checking PRs locally ("How to check" lists)
- Claude, when writing those lists

### What
- A fresh local database is almost empty (2 players and a couple of games per app), so leaderboards, statistics and commands like `merge_players` have nothing real to show.
- The alternative, copying the production database, works but means logging in locally with production accounts and keeping a copy of real data on the laptop.
- Add a one-time way to fill an empty local database with made-up players and games for every game. After that the owner keeps working with that local data.

### Why
- PRs can be checked on realistic-looking data without touching or copying production.

### Acceptance Criteria
- [x] One command fills an empty local database with made-up players and a few months of games for Yamb, Squash and Sjoelen, enough that leaderboards and statistics look like real use.
- [x] It includes a few tricky cases worth seeing: names that differ only in capitals or spaces, look-alike names, a guest who played once, and squash sets of different types.
- [x] It refuses to run when `DEBUG` is off, and when the database already contains games, so it can never touch production or mix with real data.
- [x] It doesn't create or change login accounts; the owner keeps their own local admin account.
- [x] Tests: it creates data on an empty database, refuses on a non-empty one, and refuses with `DEBUG` off.
- [x] `docs/` explains how to start over: back up or delete the local `db.sqlite3`, run `migrate`, `createsuperuser`, then this command.

### Notes
- Requested by the owner on 2026-12-05 while checking shared-004b PR 1.
- Build it **after** shared-004b, so it writes games against the shared player list instead of the old per-game player tables.
- Made-up names only; nothing copied from production.
- Done 2026-12-10: `python manage.py load_demo_data` (logic in `home/services/demo_data/`), how-to in `docs/LOCAL_DEMO_DATA.md`. Agreed with the owner at the plan step: the shared player list doesn't allow names that differ only in capitals (since shared-004b), and the app's player pages also ignore extra spaces, so the demo data only has look-alikes (no "same name, different spelling" pairs the app itself would refuse). A first version had "Anna  Bakker" (extra space); the owner found it confusing on the Players page (2026-12-11), so it was replaced, and the remaining gaps (Django admin and the database don't ignore spaces) became [`shared-013`](../to-do/shared-013-player-names-ignore-extra-spaces-everywhere.md). The old per-game player tables are left empty.
