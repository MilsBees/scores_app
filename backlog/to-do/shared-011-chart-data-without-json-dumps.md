# Statistics views hand chart data to the templates as plain data

**Epic:** Code quality

### Who

- Whoever works on the statistics pages next (no visible change for users)

### What

- The Yamb, Squash and Sjoelen statistics views turn their chart data into JSON text with `json.dumps` before passing it to the template.
- Since shared-010 the templates put that text through `json_script`, so each page has to decode it twice (`readChartData` does `JSON.parse(JSON.parse(...))`).
- shared-010 couldn't change the views, because PR #8 (shared-004b PR 3) was changing the same view files.

### Why

- Code cleanliness: one decode instead of two, and the context holds real data, which tests can inspect directly.

### Acceptance Criteria

- [ ] The statistics views pass dicts/lists, not `json.dumps` text, for the chart data.
- [ ] `readChartData` decodes once; the shared-010 tests (`config/tests/chart_safety.py`) are updated and still pass.
- [ ] The charts look and work the same as before.

### Notes

- Start after PR #8 is merged. Small change: about 3 lines per view, 1 line per template, and the test helper. Could be folded into shared-001 (splitting the views) if that comes first.
