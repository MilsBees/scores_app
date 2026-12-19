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

- [x] In 2027 the charts show the games of 2027, without a code change every year.
- [x] Hovering over a dot shows the date and number of games of that dot.
- [x] Tests for the year; a "How to check" step for the tooltip.

### Notes

- Best done before 1 January 2027. The bigger rework of these charts is [`shared-002`](../to-do/shared-002-games-over-time-ytd.md); this item is only the bugs.

### Done (2026-12-19)

The owner asked to overhaul the charts at the same time, ready for a time period selector like Lichess's ([`shared-022`](../to-do/shared-022-time-period-selector.md)), without building the selector yet. Owner's choices: the charts are for everyone, just for fun; Chart.js with nothing new; count games, not players; done means it also works on a phone, looks the same on all three pages, shows the right date and count on hover, and shows the past year.

- One shared chart (`templates/includes/games_over_time.html`) and one shared piece of Python (`home/services/games_over_time.py`) for all three pages.
- Bars per week over the past year, moving along with today. The five periods are defined but not choosable yet.
- Yamb and Sjoelen now count games: a game of 4 players is 1, as Squash already counted matches. The Sjoelen chart follows the "Include incomplete games" tick box, and the Squash chart the set type.
- Hovering shows the week and the number of games.
