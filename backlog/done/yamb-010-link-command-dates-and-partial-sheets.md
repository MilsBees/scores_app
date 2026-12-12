# Link old scoresheets that cover only part of a game, and keep dates right

**Epic:** Score entry and correct numbers · done (owner's request, 2026-12-12)

### Who
- The owner, who links the old scoresheets with `link_yamb_scoresheets`; everyone reading the Yamb statistics

### What
- `--record` gave a game today's date instead of the date it was played.
- On the live data, 11 old sheets belong to a recorded game that also has a player without a sheet (for example Liesbeth's sheet, with Maurice's score typed in). The command reported 5 of them as "different score" and 6 as "never recorded", and couldn't link any of them. Following that advice would have overwritten correct scores or counted games twice.

### Why
- Wrong dates and double games make the statistics wrong.

### Acceptance Criteria
- [x] A game added with `--record` gets the date and time its scoresheet was made.
- [x] A sheet whose scores are all in a recorded game with more players is listed as already on the leaderboard. `--link` connects it without changing any score, and `--record` refuses it.
- [x] A recorded game that exactly fits another sheet is no longer suggested.
- [x] Tests reproduce each problem first, then pass.
