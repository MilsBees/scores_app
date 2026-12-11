# Thorough security audit

**Epic:** Security · **First step of that epic**

### Who
- Everyone using the app; the owner, who is responsible for the data

### What
- Security work so far has been done item by item (004a login, 006 URL registry, 007 production settings, 010 chart safety). Nobody has yet looked at the whole app, the server set-up and the dependencies at once.
- Findings like shared-012 (unpinned chart libraries) and squash-005 (unsafe dead template) turned up by accident. An audit looks for the rest on purpose.

### Why
- Security is a stated goal of the app: anyone can view, only the right people can change data, and no data is ever lost.

### Acceptance Criteria
- [ ] A written report (`docs/security-audit-2026-12.md`) that covers every area in the checklist below. For each area it says: what was checked, how, what was found, and "nothing found" where that is the case.
- [ ] Every finding has a severity (high / medium / low) and becomes its own backlog item in the Security epic (or joins an existing one, such as 004c or 012).
- [ ] High findings are shown to the owner straight away, in chat, before the report is finished.
- [ ] The audit changes no code and touches no production data or server. Things only the owner can see (PythonAnywhere settings) go into an owner checklist in the report.

### Audit checklist (the plan)

| # | Area | What to check | How |
|---|---|---|---|
| 1 | **Who can change data** | Every URL that creates, edits or deletes needs a login; POST + CSRF only; no state change on GET; the gap until 004c (any logged-in user can change anything) | Read every view and `config/url_registry.py`; the existing "every write URL rejects anonymous" test; try URLs by hand locally |
| 2 | **Logging in** | Login, logout, password change, the rate limit (`accounts/ratelimit.py`) and how it behaves behind PythonAnywhere's proxy (real client address); session lifetime; password rules | Code review; local tests |
| 3 | **Wedding board** | Passphrase login, its rate limiting, the JSON API, noindex, that it shares no data with the games | Code review of `wedding/` |
| 4 | **Django admin** | Who has staff accounts, the admin URL, what admin lets you delete | Code review + owner checklist |
| 5 | **Injected content (XSS)** | Every `|safe`, `mark_safe`, `json_script`, inline script and player-name output | Search all templates and Python; follows up shared-010 and squash-005 |
| 6 | **Settings and secrets** | `manage.py check --deploy` with production-like settings; DEBUG, SECRET_KEY, ALLOWED_HOSTS, cookies, HSTS; that `.env`, `db.sqlite3` and the backup copies are never committed or served | Run the check locally; search git history for secrets |
| 7 | **Browser security headers** | Content-Security-Policy, X-Frame-Options, Referrer-Policy, X-Content-Type-Options | Check the response headers locally; owner checks the live site headers with a free online scanner |
| 8 | **Libraries** | Django and other packages against known vulnerabilities; the CDN chart libraries (shared-012) | `pip-audit` locally; compare with Django's security releases |
| 9 | **Data safety** | Are backups made regularly, kept off the server, and has a restore ever been tested? What happens if the SQLite file is lost? | Read `docs/DEPLOY.md` + owner checklist |
| 10 | **Privacy** | What the public can see about players (names, games); what a future personal dashboard (shared-005) would expose; error pages | Review the public pages logged out |
| 11 | **Code-level scan** | Common Python security mistakes | `bandit` locally, plus `/security-review` on the whole codebase and an independent subagent review |

### Notes
- Run it after shared-004b PR 4, so the audit sees the final player model. 004c and 004d each get their own `/security-review` when they are built; the audit doesn't wait for them, but lists what they must cover.
- Repeat a lighter version once a year, or after any big change to logins or permissions.
