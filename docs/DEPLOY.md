# Deploying to PythonAnywhere

The app runs on PythonAnywhere using SQLite (`yamb_scores/db.sqlite3` on the server). Deploying is manual and takes a few minutes. A reload causes only a few seconds of downtime.

The paths below assume the repo is checked out at `~/scores_app` on the server, which matches the wedding README. Adjust them if yours differs.

## Before you start

- The PR is merged into `main` on GitHub and CI is green.
- Read the PR's **Deploy notes**: is there a migration? new settings or env vars?
- `SECRET_KEY` is in `yamb_scores/.env` on the server (see [Is a secret key set?](#is-a-secret-key-set-doesnt-print-it)). Without it, the commands below refuse to run.
- **Force HTTPS** is switched on in the PythonAnywhere **Web** tab.

## Steps (in a PythonAnywhere Bash console)

```bash
cd ~/scores_app

# 1. Note the current commit, so you can go back to it
git rev-parse HEAD > ~/last_deployed_commit.txt

# 2. Back up the database (always; it's cheap)
mkdir -p ~/db_backups
cp yamb_scores/db.sqlite3 ~/db_backups/db-$(date +%Y%m%d-%H%M%S).sqlite3

# 3. Get the new code
git pull origin main

# 4. Update dependencies (activate your virtualenv first if you use one)
pip install -r requirements.txt

# 5. Apply migrations and static files
cd yamb_scores
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
```

6. Open the PythonAnywhere **Web** tab and click **Reload**.
7. Smoke-check the live site: the home page, then each game's leaderboard and statistics page, then any page the PR changed.
8. **Once, after the first deploy with the login page (`shared-004a`):** check that the wrong-password pause applies per visitor. On your phone using mobile data (not Wi-Fi), enter a wrong password 5 times at `/accounts/login/` until you see "Too many wrong attempts". Then log in on your computer over Wi-Fi with the right password. If that works, each visitor has their own count. If the computer also shows "Too many wrong attempts", everyone shares one count: note it as a new backlog item.

## Rollback

If something is wrong after a deploy:

```bash
cd ~/scores_app
git checkout $(cat ~/last_deployed_commit.txt)
```

- **If the deploy included a migration**, also restore the backup you made in step 2. Stop and think first: any scores entered *after* the deploy will be lost, so note them down to re-enter.
  ```bash
  cp ~/db_backups/<the-backup-file>.sqlite3 yamb_scores/db.sqlite3
  ```
- Reload in the **Web** tab and smoke-check the site again.
- Then fix forward on a new branch, and run `git checkout main` on the server before the next deploy.

## Production settings checklist

Put these in `~/scores_app/yamb_scores/.env` on the server, one `NAME=value` per line. That file is read both by the website and by `manage.py` commands in a Bash console. Values set only in the WSGI file (`os.environ[...]`) are invisible to the Bash console. Never put any of these in git.

| Setting | Value in production | Required? |
|---|---|---|
| `SECRET_KEY` | a long random value, unique to the server (see below) | **Yes.** Without it the site and every `manage.py` command refuse to start |
| `ALLOWED_HOSTS` | your site's domain, for example `<user>.pythonanywhere.com` | Yes |
| `DEBUG` | `False`, or leave it out | No (defaults to `False`) |
| `WEDDING_PASSPHRASE_HASH` | see `yamb_scores/wedding/README.md` | For the wedding board |
| `SECURE_HSTS_SECONDS` | `3600` (1 hour) by default; raise to `31536000` (1 year) once HTTPS has worked for a while | No |
| `HTTPS_ONLY` | leave it out. Only for running with `DEBUG=False` over plain HTTP, which production never does | No |

In production (`DEBUG=False`), login and form (CSRF) cookies are only sent over HTTPS, and browsers are told to keep using HTTPS (HSTS). Redirecting plain `http://` visitors to `https://` is done by PythonAnywhere's **Force HTTPS** switch in the **Web** tab, not by Django.

### Is a secret key set? (doesn't print it)

```bash
cd ~/scores_app/yamb_scores
python -c "from decouple import config; k = config('SECRET_KEY', default=''); print('OK: SECRET_KEY is set' if k and not k.startswith('django-insecure') else 'MISSING: add SECRET_KEY to .env')"
```

If it says MISSING, also open the WSGI file (**Web** tab → *WSGI configuration file*) and look for a `SECRET_KEY` line:
- **Found there:** copy that same value into `.env` as `SECRET_KEY=...`, then delete the line from the WSGI file so there's only one place to look. (If both exist, the WSGI value wins for the website.) Keeping the same value means nobody gets logged out.
- **Not found anywhere:** generate a new one (below) and add it to `.env`. A new key logs everyone out once (including the wedding board). That's harmless; they just log in again.

To generate a secret key:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### Is HSTS being sent? (after deploying shared-007)

```bash
curl -sI https://<your-domain>/ | grep -i strict-transport
```

- A `strict-transport-security: max-age=3600` line means everything works.
- No output means PythonAnywhere doesn't pass on the "this was HTTPS" header. Nothing is broken (cookies are still HTTPS-only and Force HTTPS still redirects); HSTS just isn't active. Mention it in the next session.

## Backups

Keep a few recent files in `~/db_backups/` and occasionally download one to your own computer. You can delete old ones to save space.
