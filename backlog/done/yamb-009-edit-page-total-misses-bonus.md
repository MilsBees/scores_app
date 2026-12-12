# The edit page shows a final score without the H+L bonus

**Epic:** Score entry and correct numbers · done in the yamb-002 PR (owner's request, 2026-12-12)

### Who
- Anyone correcting a Yamb scoresheet

### What
- While you edit a sheet, the page adds up the totals itself, but forgets the 30 bonus points for a column where H + L is 50 or more.
- The saved score **is** right, because the server calculates it again. Example: the page showed 922, and 952 was saved.
- The page also shows a total for a row that has a wrong value in it, such as 90 in row S. That value can't be saved.
- Found 2026-12-12 while fixing the review points of yamb-002. It was already like this before.

### Why
- A score that changes when you press Save makes people doubt the app.

### Acceptance Criteria
- [x] The totals on the edit page are always the same as what gets saved, including the bonus.
- [x] A row with a wrong value shows no total.

### Notes
- The new-scoresheet page does this right (`yamb/static/yamb/js/scoresheet.js`). The edit page now follows the same rules, but in its own script: if the scoring rules change, update both.
