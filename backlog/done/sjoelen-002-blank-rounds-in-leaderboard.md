# Blank rounds give inconsistent Sjoelen leaderboard numbers

**Epic:** Score entry and correct numbers

### Who

- Sjoelen players looking at the leaderboard

### What

- The new-game form lets you leave a round blank.
- A game with a blank round counts as `round_1 + round_3` (the blank round as 0) in the top/bottom scores lists and in the median. The leaderboard's **best** and **average** columns, however, add the rounds up in the database, where one blank round makes the whole game total empty, so that game is silently left out.
- Example: five games of 120 plus one game of 90 / blank / 90. The top-scores list shows 180, but the player's best score shows 120 and the average ignores that game.
- Found by shared-006. The test is `sjoelen/tests/test_score_rules.py::test_game_with_blank_round_counts_in_leaderboard_like_everywhere_else`, currently marked as an expected failure.

### Why

- Every page should agree on a game's total.

### Acceptance Criteria

- [x] Decide which rule is right: (a) a blank round counts as 0 everywhere, or (b) all three rounds are required when saving a game (and then check whether existing games have blank rounds).
- [x] The leaderboard's best, average and median, the top and bottom lists, and the statistics page all use the same total.
- [x] The expected-failure marker on the test is removed and the test passes.

### Notes

- Decided 2026-12-14 (owner): a blank round counts as 0 everywhere, and the score is labelled **Incomplete**, like an incomplete Squash set. A round of 0 is a played round.
- A player without any round filled in is refused on the New game form (owner, 2026-12-14); one or two rounds is fine.
- The label is worked out from the blank rounds, so there is no migration and no stored score changes.
- Owner review 2026-12-19:
  - The leaderboard leaves incomplete games out by default, with an "Include incomplete games" tick box (as Squash does). A player needs 5 complete games to appear without ticking it.
  - The statistics page has the same tick box, on by default. Unticked, the "Incomplete Games" tile says 0.
  - In Round Extremes a blank round counts as 0, so while incomplete games are included it is the lowest round, labelled Incomplete.
- Admin → Sjoelen scores can be filtered on incomplete, to find old ones and fill in a missing round.
- Also fixed: the game list showed a real 0 as "-", empty boxes on the New game form showed a grey 0, and a row with only zeros and no player crashed instead of asking for a player.
