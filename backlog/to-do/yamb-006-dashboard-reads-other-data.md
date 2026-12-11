# The Yamb dashboard page shows different numbers from the leaderboard

**Epic:** Look and feel (UX/UI) (decided as part of shared-016)

### Who
- Anyone who opens `/yamb/dashboard/`

### What
- Found during yamb-003 (see `docs/yamb-game-vs-scoresheet.md`).
- The dashboard counts games, averages and top players from scoresheets only. The leaderboard and stats count recorded games. So the numbers disagree (paper games missing, unrecorded sheets included).
- The page has no menu link, so it may be a leftover experiment.

### Why
- Two different "average score" numbers for the same player is confusing.

### Acceptance Criteria
- [ ] Owner decides: remove the page, or make it read the same data as the leaderboard.
- [ ] Tests cover the chosen behaviour.

### Notes
- Small. Could be folded into shared-008.
