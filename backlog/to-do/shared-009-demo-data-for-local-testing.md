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
- [ ] One command fills an empty local database with made-up players and a few months of games for Yamb, Squash and Sjoelen, enough that leaderboards and statistics look like real use.
- [ ] It includes a few tricky cases worth seeing: names that differ only in capitals or spaces, look-alike names, a guest who played once, and squash sets of different types.
- [ ] It refuses to run when `DEBUG` is off, and when the database already contains games, so it can never touch production or mix with real data.
- [ ] It doesn't create or change login accounts; the owner keeps their own local admin account.
- [ ] Tests: it creates data on an empty database, refuses on a non-empty one, and refuses with `DEBUG` off.
- [ ] `docs/` explains how to start over: back up or delete the local `db.sqlite3`, run `migrate`, `createsuperuser`, then this command.

### Notes
- Requested by the owner on 2026-12-05 while checking shared-004b PR 1.
- Build it **after** shared-004b, so it writes games against the shared player list instead of the old per-game player tables.
- Made-up names only; nothing copied from production.
