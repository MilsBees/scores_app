# Safe player names in the statistics charts

### Who

- Everyone who opens a statistics page (no login needed)

### What

- The statistics pages put player names into the page's chart script with `|safe`:
  - Yamb: `yamb/templates/scores/yamb_statistics.html`
  - Squash: `squash/templates/squash/statistics.html`
  - Sjoelen: `sjoelen/templates/sjoelen/statistics.html`
- A player name containing `</script>` would let a logged-in user run their own script in every visitor's browser.
- Found by the security review of shared-004b PR 2 on 2026-12-08. It was already possible before that PR, so it isn't fixed there.

### Why

- Security is the main goal (see ROADMAP). Only logged-in people can name players, but a typo'd or pasted name should never be able to break or take over a page.

### Acceptance Criteria

- [x] Chart data reaches the page through Django's `json_script` (as the wedding board already does), not `|safe`.
- [x] A test names a player `</script><script>alert(1)</script>`, opens each statistics page, and checks that the name is shown as text and never runs.
- [x] The charts look and work the same as before.

### Notes

- Done 2026-12-10. Template-only fix: PR #8 (shared-004b PR 3) was changing the game views at the same time, so the views still send `json.dumps` text and each page decodes it twice (`readChartData`). Dropping that is `shared-011`.
- The tests live in each game's `tests/test_statistics_chart_safety.py`, with the shared checks in `config/tests/chart_safety.py`.
