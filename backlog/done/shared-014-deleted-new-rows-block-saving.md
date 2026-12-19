# A deleted extra row can block saving a game

**Epic:** Score entry and correct numbers

### Who
- Anyone entering a Yamb game or a Squash session who adds a row with "+ Add" and then deletes it again

### What
- On Yamb **New game** and Squash **New session**, pressing Delete on a row only hides it. That's right for rows that already existed, but it also happens to rows that were just added with "+ Add".
- The hidden row still has empty player dropdowns marked as required, so the browser refuses to save the form, and the reason sits in a row nobody can see.
- So: press "+ Add", change your mind, press Delete, fill in the rest, press Save, and nothing happens.
- Found 2026-12-11 by the code review of shared-004b part 3 (the player dropdown rework). It was already like this before that change.

### Why
- A Save button that silently does nothing is exactly the kind of thing the parents can't work around.

### Acceptance Criteria
- [x] Deleting a row that was added on the page removes it, or at least stops it from blocking the save.
- [x] ~~Rows that already existed still go through the formset's DELETE box as now.~~ Not needed: these pages only enter new games and never show saved rows.
- [x] Checked on Yamb New game, Squash New session and Sjoelen New game (Sjoelen's rows aren't required, but it uses the same pattern).
- [x] Tests where possible, and a "How to check" list for the parts only the browser shows.

### Notes

- Done 2026-12-14. Delete now takes the row out of the page on Yamb New game, Squash New session, Squash New match and Sjoelen New game.
- The total row count sent to the server must stay as it is after a delete. The server skips the missing number, but with a lower total it would drop the last row.
- If saving is refused for another reason, the removed row can come back as an empty row. It doesn't block saving.
