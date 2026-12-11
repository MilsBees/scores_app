# Measure how fast each page is

**Epic:** Performance · **First step of that epic**

### Who
- Whoever works on speed next; indirectly everyone

### What
- The statistics pages load very slowly, and other pages may be slow too, but there are no numbers: which pages, how slow, and why (too many database queries, calculations in Python, large chart libraries).

### Why
- You can only make the app faster, and prove it, if you measure first. These numbers decide what shared-003 fixes first.

### Acceptance Criteria
- [ ] A local measurement of every page using the demo data (`load_demo_data`): load time, number of database queries, and page size.
- [ ] A short table in this item with the slowest pages and the likely cause of each.
- [ ] A test that fails if the number of queries on the main list and statistics pages grows again (one per page).
- [ ] The owner notes how slow the statistics page feels on the live site, since PythonAnywhere is slower than a laptop.

### Notes
- Debug Toolbar (or similar) only locally, never in production.
