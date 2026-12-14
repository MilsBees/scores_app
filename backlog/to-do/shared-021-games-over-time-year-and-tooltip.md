# "Games Over Time" stops at the end of 2026 and shows wrong dates

**Epic:** Score entry and correct numbers

### Who

- Everyone looking at the statistics pages

### What

- The "Games Over Time" charts on the Yamb, Squash and Sjoelen statistics pages are built for 1 January to 31 December 2026. Games played from 1 January 2027 won't appear.
- On the Yamb and Sjoelen pages, hovering over a dot shows the wrong date. Days without games are left out of the dots, but the tooltip looks the date up as if they were still there, so the first dot of the year always says 1 January.
- Found 2026-12-14 by the code review of sjoelen-002. Both were already there before that change.

### Why

- New games seem to be missing from the chart as soon as the new year starts.

### Acceptance Criteria

- [ ] In 2027 the charts show the games of 2027, without a code change every year.
- [ ] Hovering over a dot shows the date and number of games of that dot.
- [ ] Tests for the year; a "How to check" step for the tooltip.

### Notes

- Best done before 1 January 2027. The bigger rework of these charts is [`shared-002`](shared-002-games-over-time-ytd.md); this item is only the bugs.
