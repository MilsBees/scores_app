# Deleting a scoresheet leaves its recorded game behind

**Epic:** Score entry and correct numbers · merged into [`yamb-002`](yamb-002-submit-from-scoresheet.md) (owner's choice, 2026-12-11)

### Who
- Yamb players who delete a scoresheet (for example a test or a mistake)
- Everyone reading the leaderboard and statistics

### What
- Found during yamb-003 (see `docs/yamb-game-vs-scoresheet.md`).
- Deleting a scoresheet removes the sheet, but the recorded game (`Game` / `Score`) made from it on the New game page stays. It keeps counting on the leaderboard and stats.
- Cause: the scoresheet and the recorded game aren't linked (same root cause as yamb-004).

### Why
- A deleted game that still counts gives wrong statistics, and the user can't tell.

### Acceptance Criteria
- [ ] Deleting a scoresheet that was recorded asks whether to remove the recorded game too; nothing is removed without asking.
- [ ] A test proves the behaviour.

### Notes
- Needs the link between scoresheet and recorded game that yamb-003 recommends; best done together with yamb-002.
