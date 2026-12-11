# Changing a scoresheet to a player already in that game crashes

**Epic:** Score entry and correct numbers · done in the yamb-002 PR (owner's request, 2026-12-11)

### Who
- Anyone correcting the player on a Yamb scoresheet

### What
- On a game with Anna and Bram, edit Bram's sheet and pick Anna as the player, then Save: the app shows an error page (a database error) instead of a friendly message.
- Cause: one player can only have one sheet per game, but the edit form doesn't check that, because the game isn't part of the form.
- Found 2026-12-11 by the code review of yamb-002. It was already like this before.

### Why
- An error page is exactly what the parents can't work around. Nothing is saved, so no data is lost.

### Acceptance Criteria
- [x] Saving shows a clear message ("Anna already has a sheet in this game") and changes nothing.
- [x] A test reproduces the crash first, then passes.
