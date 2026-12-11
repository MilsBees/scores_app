# Demo data for a local database

`python manage.py load_demo_data` fills an **empty local** database with made-up players and about four months of Yamb, Squash and Sjoelen games. Use it to check PRs on realistic-looking leaderboards and statistics without copying the production database.

It's only for your own computer. It never runs on PythonAnywhere.

## What you get

- **Players:** 9 made-up people with no login accounts:
  - look-alike names: Jan de Vries, Jan de Vries Jr. and Jaap de Vries
  - an occasional player, Femke Jansen, with only a few games (tick "Show players with <5 games" on the Sjoelen leaderboard to see this player)
  - a guest, Guest Sam, who played one Sjoelen game
- **Yamb:** about 38 games, averaging about 585 (roughly 525 for the weakest player up to 625 for the strongest, like real games). About half have full scoresheets, which feed the dashboard and the row records on the statistics page. Every game also has quick scores, which feed the leaderboard.
- **Squash:** a session about every week, with several matches each. Some sessions use 11-point sets and some 21-point. There are close "win by two" sets, and some sessions end with an unfinished set.
- **Sjoelen:** 30 games with 2 to 5 players. A few have a blank third round.

The data is the same every time you run the command. Dates are relative to today, so the "over time" charts always show the last four months.

## When the command refuses

It changes nothing and stops with a message when:

- **`DEBUG` is off.** That's how the live server is set up. Locally, set `DEBUG=True` in `yamb_scores/.env`.
- **The database already has players or a Yamb, Squash or Sjoelen game.** Demo data never mixes with real players or games. Start a fresh database instead (see below).

It doesn't create or change login accounts, so your own local admin account stays as it is.

## Starting over with a fresh local database

Run these in PowerShell from the repo folder, with the venv active:

```powershell
cd yamb_scores

# 1. Keep your current local database, just in case (or delete it if you don't need it)
Move-Item db.sqlite3 "db-before-demo-$(Get-Date -Format yyyyMMdd-HHmm).sqlite3"

# 2. Create an empty database with all the tables
python manage.py migrate

# 3. Your own local admin account (pick any username and password)
python manage.py createsuperuser

# 4. Fill it with demo data
python manage.py load_demo_data
```

Then run `python manage.py runserver`, open http://127.0.0.1:8000/ and log in with the account from step 3.

To go back to your old local database, stop the server, delete `db.sqlite3` and rename your backup to `db.sqlite3`. Every `*.sqlite3` file is ignored by git, so none of these files can be committed by accident.
