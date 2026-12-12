# One "New" button for Squash

**Epic:** Look and feel (UX/UI)

### Who
- Anyone entering Squash results

### What
- The Squash menu has two buttons, **New match** and **New session**. Both are a way to enter new results, so it isn't clear which one to pick.
- Yamb had the same problem with "New game" and "Scoresheet". Since the yamb-002 PR, its one **New game** button first asks how you want to fill it in.
- Asked by the owner on 2026-12-12, while reviewing yamb-002.

### Why
- One obvious place to start, and the same pattern in every game.

### Acceptance Criteria
- [ ] The Squash menu has one button for entering something new. It leads to a page where you choose a single match or a whole session, each with one line of explanation.
- [ ] Both existing pages and their addresses keep working.
- [ ] Logged-out visitors don't see the button.

### Notes
- Example to follow: `yamb/templates/scores/choose_new_game.html`.
- Fits with the route review (shared-016), but is small enough to do on its own.
