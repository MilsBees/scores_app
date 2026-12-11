# Unified player model

**Epic:** Accounts and players · PR 4 left (next after the scoring bugs)

Part 2 of the login system (follows [`shared-004a`](../done/shared-004a-login-and-write-protection.md)).

### Who

- Admins managing players; all users, indirectly

### What

- Player models are duplicated across Yamb, Squash and Sjoelen. The same person exists up to three times, and there is no link between a player and a login account.

### Why

- One player per person makes managing players simpler and enables "my games" (shared-004c, shared-005).

### Acceptance Criteria

- [x] A shared `accounts.Player` model with `name` (required, unique ignoring capitals) and `user` (optional link to a login account). *(PR 1)*
  - **Linked player:** has an account and can log in. The owner links them in admin.
  - **Guest player:** just a name (for casual or one-time players), recorded by someone with an account.
- [x] Deleting a login account never deletes the player or any game; the link is just cleared. *(PR 1)*
- [x] Existing players can be merged by name (ignoring spaces and capitals) without touching any game or score: a dry-run report on the server first, then `--apply`. *(PR 1: `manage.py merge_players`)*
- [x] Yamb, Squash and Sjoelen use `accounts.Player`. All views, forms, templates, stats and admin work as before. *(PR 2)*
- [x] Deleting a player is never refused because they still have games (owner's correction, 2026-12-08). *(PR 2)*
  - First a warning, then "Are you sure?". Nothing is deleted before confirming.
  - A login account is left alone, and a player with one keeps their name (owner's choice, 2026-12-09). Only the person themselves (shared-005) or the owner in admin deletes an account.
  - Solo games (they were the only player): the person deleting chooses to remove or keep them.
  - Games played with others always stay, with the name still on them.
  - The name only disappears completely once it has no games left.
  - The messages say plainly why a name stays, and that nothing changed when nothing could be removed (owner's review, 2026-12-09).
- [x] Every game's Players page lists everyone, the same as the player dropdowns; stats only show who played that game (owner's review, 2026-12-09). *(PR 2)*
- [x] Picking players in a new game is quick (owner's choice, 2026-12-09, replaces the type-to-search idea). *(PR 3)*
  - The dropdown shows the logged-in person first (if their login is linked), then people who played *that* game in the last 6 months. Nothing is filled in automatically.
  - Everything happens inside the dropdown (owner's rework, 2026-12-11). There is no separate "Show all players" button.
  - "＋ Show more players" keeps the list open and adds the "Other players" group at the end, briefly highlighted with a "5 more players added" line. Every dropdown on the page then lists everyone.
  - "＋ Add a new player" turns the dropdown into a text field, with a ✕ to go back to the list. An existing name (capitals don't matter) is reused, never duplicated.
  - Without JavaScript, or if nobody played that game recently, the dropdown simply shows everyone.
  - Used in Yamb new game and scoresheet, Squash new match and session, and Sjoelen new game.
- [ ] The old per-app player models are removed only after the switch has been verified in production. *(PR 4)*
- [ ] Every migration is reversible; each deploy has a backup-restore path and the merge has a dry run on the server (owner's choice: no copy of the production database).

### Plan (approved 2026-12-05)

Four PRs, each deployed on its own:

1. `shared-004b-1-shared-player-list`: shared model, `person` link on the old player models (set automatically on save), `merge_players` command, admin. Nothing changes for users.
2. `shared-004b-2-games-use-shared-players`: the games point at `accounts.Player` (`PROTECT` instead of `CASCADE`); per-game player pages work on the shared list; old tables kept frozen for rollback.
3. `shared-004b-3-player-dropdown`: a shorter player dropdown (this game's recent players first) with "show more" and "add new player" (revised 2026-12-09).
4. `shared-004b-4-remove-old-player-tables`: after PR 2 has run fine in production.

### Notes

- Players don't need an account to take part in a game.
