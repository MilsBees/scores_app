# Submit a new Yamb game directly from the scoresheet

**Epic:** Score entry and correct numbers

### Who

<!--Who does this benefit or who will this affect? Who should be able to view this?-->

- Yamb players

### What

<!--What problem needs addressing?-->

- Currently, we have seen cases where a user has filled in the scoresheet and pressed submit. This directs them to the New Game page, where they need to submit again to record the match.
- We would like to make it so you can submit a New Game directly from a filled in scoresheet

### Why

<!--What value does this add?-->

- If a user forgets to submit again, we will be missing data, which is a shame. 

### Acceptance Criteria

<!--Testable done conditions; avoid implementation detail.-->

- [ ] When a scoresheet is complete and a final score has been calculated, the user can submit the score as a new game directly

### Notes
- **yamb-003 outcome:** build the link between a scoresheet game and its recorded game here (saving records it, editing updates it, deleting asks; also closes yamb-005). Do it after shared-004b. See [`docs/yamb-game-vs-scoresheet.md`](../../docs/yamb-game-vs-scoresheet.md).
