# Player names ignore extra spaces everywhere

**Epic:** Accounts and players

### Who
- Everyone looking at the Players page or a leaderboard
- The owner, when adding or fixing players in Django admin

### What
- The app's own Add and Edit player pages already treat "Anna Bakker", "anna bakker" and "Anna  Bakker" (extra space) as the same person and refuse the duplicate.
- Two places don't:
  - **Django admin's Player page** saves names exactly as typed. It catches a capitals-only duplicate (the database refuses it), but not one that differs by an extra space.
  - **The database rule** only ignores capitals, not spaces.
- So "Anna Bakker" and "Anna  Bakker" can still exist side by side, and on the Players page they look identical (browsers hide the double space). Found 2026-12-11 while checking shared-009's demo data.

### Why
- Two entries that look the same but are different players split one person's games, and the parents can't tell which one to pick.

### Acceptance Criteria
- [ ] Saving a player anywhere (the app's pages, Django admin, commands) stores the name trimmed, with single spaces between words.
- [ ] Django admin refuses a name that matches an existing player once spaces and capitals are ignored, with a clear message.
- [ ] The database itself refuses such a duplicate as a last safety net (a backward-compatible, reversible migration).
- [ ] Before that migration ships: a check (dry run) that the live database has no such pairs, and if it does, they're merged first (`merge_players` or by hand), with the owner's OK.
- [ ] Tests for each of the above.

### Notes
- `accounts/services/players.py` already has `normalise()` and `name_key()`, which the player form and `merge_players` use.
- Any PR with a migration says "back up the DB before deploying" in its deploy notes.
