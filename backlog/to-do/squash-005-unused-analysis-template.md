# Remove (or make safe) the unused Squash analysis template

**Epic:** Security

### Who

- Nobody today: no URL or view renders `squash/templates/squash/analysis.html`

### What

- The template still pastes player data into its script with `|safe` (`players`, `all_sessions`, `trend_data`): the same pattern shared-010 removed from the statistics pages.
- If a later change routes the page again, a player name containing `</script>` could run a script for every visitor.
- Found by the code review of shared-010 on 2026-12-10.

### Why

- Security and a tidy codebase: dead code with a known unsafe pattern shouldn't be waiting to be reused.

### Acceptance Criteria

- [ ] `analysis.html` is deleted, or, if the owner wants the page back, it uses `json_script` and gets the shared-010 safety test (`config/tests/chart_safety.py`).
- [ ] No template in the project uses `|safe` on data that contains player names.

### Notes

- Ask the owner first whether the old analysis page is still wanted.
