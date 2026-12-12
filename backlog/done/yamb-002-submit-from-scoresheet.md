# Link each scoresheet to its recorded game

**Epic:** Score entry and correct numbers · done (2026-12-11)

Combines three items (owner's choice, 2026-12-11: fix them together and deploy them together, so there's no period of fixing scores by hand in Django admin):
- **yamb-002:** after saving a scoresheet you had to press Save a second time on "New game". If you forgot, the game never reached the leaderboard.
- **yamb-004:** editing a scoresheet and saving the pre-filled "New game" page recorded the game a second time.
- **yamb-005:** deleting a scoresheet left its recorded game on the leaderboard.

### Who
- Yamb players who use the scoresheet; everyone reading the Yamb leaderboard and statistics

### What
- The scoresheet (`YambGame` / `YambScoresheet`) and the recorded result (`Game` / `Score`) are not linked, so nothing keeps them in step. See [`docs/yamb-game-vs-scoresheet.md`](../../docs/yamb-game-vs-scoresheet.md) (yamb-003, option A).

### Why
- Missing, duplicate and deleted-but-still-counted games make the leaderboard and statistics wrong. The app is in daily use, so this comes first.

### Acceptance Criteria
- [x] A scoresheet game has an optional link to its recorded game. The migration is reversible and leaves old data untouched.
- [x] Saving a new scoresheet records the game straight away, once every sheet in it is complete. There's no second Save on "New game".
- [x] A half-filled game is not recorded yet; it's recorded as soon as its last sheet is completed.
- [x] Editing a sheet updates the recorded scores. It never creates an extra recorded game.
- [x] Deleting a sheet of a recorded game asks whether to remove that score from the leaderboard too. Nothing is removed without that choice.
- [x] The scoresheet page says plainly whether the game is on the leaderboard.
- [x] "New game" still works for games played on paper.
- [x] Old data: a command (dry run first, then `--apply`) links old sheets to their recorded game when the match is certain, and lists for the owner:
  - likely duplicates (the same players on the same day as a sheet),
  - sheets that were never recorded,
  - and lets the owner link, record or remove those one by one, without Django admin.
- [x] Tests reproduce each of the three bugs first, then pass.

### Added after the owner's review (2026-12-12)
- [x] The Yamb menu has one **New game** button, which asks how to fill it in: final scores or a scoresheet. "Scoresheets" only shows the saved sheets.
- [x] The edit page fits the screen, on a phone too.
- [x] A wrong value on the edit page is explained under its row, and again if the server refuses the save.
- [x] Picking the same player twice on either New game page gives a warning straight away, and can't be saved. (Final scores used to save such a game.)
- [x] The final score shown while editing is the one that gets saved ([`yamb-009`](yamb-009-edit-page-total-misses-bonus.md)).
- Moved to its own item: [`squash-006`](../to-do/squash-006-one-new-game-button.md).
