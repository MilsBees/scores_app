# Pin the chart libraries the statistics pages load

**Epic:** Security

### Who

- Everyone who opens a statistics page

### What

- The Yamb, Squash and Sjoelen statistics pages load `https://cdn.jsdelivr.net/npm/chart.js` (always the newest version) and `https://cdn.plot.ly/plotly-latest.min.js` (an old version frozen under a "latest" name), without an integrity check.
- A new Chart.js major version could break the charts without any change on our side, and a compromised CDN file would run on our pages.
- Found while working on shared-010 on 2026-12-10.

### Why

- Security and stability: the pages should only run library code we chose and tested.

### Acceptance Criteria

- [ ] Each statistics page loads an exact version of each chart library, with an `integrity` hash (or the files are served from our own static files).
- [ ] The charts look and work the same as before (screenshots in the PR).

### Notes

- Moving from `plotly-latest` (1.x) to a current Plotly version may change how the box plots look: compare carefully, or pin the same 1.x version first.
