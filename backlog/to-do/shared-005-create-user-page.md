# User profile page

### Who

<!--Who does this benefit or who will this affect? Who should be able to view this?-->

- Players with an account (needs shared-004b)

### What

<!--What problem needs addressing?-->

- Once we have a login system implemented, a user should be able to go to their own user page and see some basic information about all the games they've played
- This overview should be basic and can also bring them to the specific apps

### Why

<!--What value does this add?-->

- A user who has played multiple games should be able to see their stats on these games quickly at a glance, without having to navigate to each app individually

### Acceptance Criteria

<!--Testable done conditions; avoid implementation detail.-->

- [ ] A user can view their own profile
- [ ] A person can always delete their account (owner's decision, 2026-12-05, corrected 2026-12-08, see shared-004b):
  - It is never refused because they still have games.
  - First a warning, then "Are you sure?". Nothing is deleted before they confirm.
  - Afterwards they are a player without an account (like Javier today): their name stays listed and on their games, and the games are no longer linked to an account.
  - If they have solo games (they were the only player), they choose whether those are removed or kept. Games played with others always stay.
  - This is the only place besides admin where an account is deleted: the Delete button on a game's Players page leaves accounts alone, because anyone logged in can press it (owner's choice, 2026-12-09).
- [ ] (Optional) Each user has a public profile with some basic info, like [here](https://www.lichess4545.com/team4545/season/48/player/MilsBees/)
