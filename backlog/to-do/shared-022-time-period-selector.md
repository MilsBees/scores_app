# Choose the time period of the "Games Over Time" charts

**Epic:** Statistics

### Who

- Everyone who looks at the statistics pages, mostly for fun (owner, 2026-12-19)

### What

- The "Games Over Time" charts on the Yamb, Squash and Sjoelen statistics pages always show the past year.
- The owner wants to pick the period, like on Lichess's rating charts: **past 3 months, past 6 months, past year, year to date, all**.

### Why

- A short period shows recent weeks clearly; "all" shows how long the games have been played.

### Acceptance Criteria

- [ ] Each "Games Over Time" chart has a choice of the five periods, the same on all three pages.
- [ ] The past year stays the default.
- [ ] Changing the period keeps the page's other choices (set type, include incomplete games).
- [ ] Works well on a phone.

### Notes

- Prepared by [`shared-021`](../done/shared-021-games-over-time-year-and-tooltip.md): `home/services/games_over_time.py` already knows the five periods (`PERIODS`) and takes the period as an argument, and the chart template `templates/includes/games_over_time.html` draws whatever period it gets. What's left: the buttons, and passing the chosen period from the page to the view.
- Bars: one per day for 3 months, per week otherwise, per month for "all" once that covers more than a year.
- Chart tool: Chart.js, nothing new (owner, 2026-12-19).
