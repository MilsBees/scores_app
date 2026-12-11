# Give the app a modern look

**Epic:** Look and feel (UX/UI)

### Who
- Everyone who uses the app

### What
- The app looks like a 1990s website: plain tables, default buttons, a different feel per game.

### Why
- A clean, consistent look is more pleasant and makes it clearer what to press, which matters most for the non-technical users.

### Acceptance Criteria
- [ ] The owner picks a direction from two or three mock-ups of the home page and one game page.
- [ ] One shared set of styles (colours, buttons, forms, tables, cards) used by every game, built mobile-first (see shared-018).
- [ ] Rolled out page by page, one game per PR, with before/after screenshots in each PR.
- [ ] Works on PythonAnywhere without a build step: plain CSS (or one small CSS library served from our own static files), no npm pipeline.
- [ ] Nothing about how the pages work changes, unless a shared-016 item asks for it.

### Notes
- Needs shared-016 first, so the new design is built around the right routes.
- Brainstorm item: shape it further when it's picked.
