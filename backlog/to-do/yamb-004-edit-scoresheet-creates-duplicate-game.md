# Editing a Yamb scoresheet records the game a second time

**Epic:** Score entry and correct numbers · merged into [`yamb-002`](yamb-002-submit-from-scoresheet.md) (owner's choice, 2026-12-11)

### Who
- Yamb players who correct a scoresheet after the game was recorded
- Everyone reading the Yamb leaderboard and statistics (they count the duplicate)

### What
- Found by the owner on 2026-12-05 while checking PR #5. The bug was already there before that PR.
- Steps: open a recorded Yamb scoresheet → Edit → Save. The scoresheet is updated correctly, but you then land on the pre-filled "New game" page, and saving that page records a **second** game. Result: one scoresheet, but two entries in "recent games".
- Cause: the scoresheet (`YambGame` / `YambScoresheet`) and the recorded result (`Game` / `Score`) aren't linked. `edit_yamb_scoresheet` saves the scoresheet and then redirects to `new_game?yamb_game_id=…`, which always creates a new `Game` (see `yamb/views.py`). Nothing tells it the game was already recorded.

### Why
- Duplicate games distort the leaderboard, averages and statistics.

### Acceptance Criteria
- [ ] Editing and saving a scoresheet never creates an extra recorded game.
- [ ] If the scoresheet's game was already recorded, its recorded scores are updated to match the edit (or the user is clearly told what happens).
- [ ] A test reproduces the duplicate first, then passes.
- [ ] Decide what to do with duplicates already in the database (list them for the owner; no automatic deletion).

### Notes
- **Reminder for the owner:** you plan a big overhaul of the app and how scores are entered once the accounts work (shared-004) is done ([`shared-008`](shared-008-score-entry-overhaul.md)). When this item comes up, ask whether to fix it on its own first or fold it into that overhaul.
- Closely related: [`yamb-002`](yamb-002-submit-from-scoresheet.md) (submit straight from the scoresheet) and [`yamb-003`](yamb-003-investigate-game-vs-scoresheet-model-overlap.md) (Game vs Scoresheet overlap). The root cause is the same: two unlinked records for one game.
- **yamb-003 outcome:** fix this on its own first, without a database change: after editing, go back to the sheet and tell the user the recorded score wasn't changed. Updating the recorded score itself comes with the link built in yamb-002. See [`docs/yamb-game-vs-scoresheet.md`](../../docs/yamb-game-vs-scoresheet.md).
