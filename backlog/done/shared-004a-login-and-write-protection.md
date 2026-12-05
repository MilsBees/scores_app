# Login page and write protection

Part 1 of the login system. The full design (including the access-control table) is in [`shared-004b`](shared-004b-unified-player-model.md), [`shared-004c`](shared-004c-ownership-permissions.md) and [`shared-004d`](shared-004d-invite-registration.md).

### Who

- All users. Anonymous visitors can still view everything.
- Regular players (including non-technical ones) who record scores

### What

- Today anyone on the internet can create, edit and delete games, scoresheets, matches and players. There are no authentication checks on any write view.

### Why

- Stops anyone who isn't allowed from changing or deleting data. This is the main security goal.
- Ships on its own, before the bigger player-model migration, so the hole closes early.

### Acceptance Criteria

- [x] Anonymous users can still view leaderboards, statistics, game history and rules.
- [x] Every create, edit and delete page and action in Yamb, Squash and Sjoelen requires a logged-in user. Anonymous users are sent to the login page and returned to where they were afterwards.
- [x] A test built on the shared-006 write-URL registry asserts that an anonymous GET or POST to **every** write URL is rejected and changes nothing in the database.
- [x] There's a simple, friendly login page (username + password, plus "remember me" so phones stay logged in for a long time) and a logout link. No Django admin is needed for normal users.
- [x] The header shows who is logged in. "New game" and similar buttons are hidden or point to login for anonymous users.
- [x] The owner can create accounts for players without them ever touching Django admin (the owner uses admin, or a small management command). This is temporary until shared-004d adds invites. *(Admin; see `docs/ACCOUNTS.md`.)*
- [x] Login attempts are rate-limited (reuse the approach from the wedding login).

### Notes

- In this step, any logged-in user can write. Finer-grained "only your own games" rules come in shared-004c.
- Depends on shared-006 (write-URL registry) and shared-007 (secure cookies / secret key).

### Owner review (PR #5)
- The "Logged in as" text was hard to read on the purple home page: it's white there now.
- People must choose their own password after the owner creates their account or resets their password in admin (new `AccountStatus` table, migration `accounts/0001`). Everyone can also change their password via "Change password" at the top right.

### Decisions (plan approval)

- Accounts are created by the owner in Django admin (`docs/ACCOUNTS.md`); no extra command.
- Anonymous visitors don't see add/edit/delete buttons; a "Log in" link sits at the top right.
- "Keep me logged in" is ticked by default and lasts 1 year; unticked, the login ends when the browser closes.
- Logging out of the scores app keeps the wedding board open (they share a browser session).
- Usernames ignore capitals when logging in.
- The rate limit counts per IP address, like the wedding login. If PythonAnywhere hides visitors' real addresses, all visitors share one count: a burst of wrong passwords would then pause login for everyone for a few minutes, but never lets anyone in.
