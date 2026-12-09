# Accounts: who can change scores

Since shared-004a, everyone can **view** scores, but only people who are **logged in** can add, edit or delete games, scoresheets, matches and players. Until invites exist (shared-004d), you create the accounts yourself in Django admin. Only you use admin; players only ever see the normal login page.

## One-time: your own admin account

You need a superuser to open `/admin/`. To check whether you already have one, run this in a PythonAnywhere Bash console:

```bash
cd ~/scores_app/yamb_scores
python manage.py shell -c "from django.contrib.auth.models import User; print(list(User.objects.filter(is_superuser=True).values_list('username', flat=True)))"
```

An empty list `[]` means there's none yet. Create one (it asks for a password):

```bash
python manage.py createsuperuser
```

## Add a player's login

1. Go to `https://<your-domain>/admin/` and log in.
2. **Users → Add user**. Enter a username (short and simple, e.g. `mama`; capitals don't matter when logging in) and a password, then **Save**.
3. On the next page, leave **Staff status** and **Superuser status** unticked. They only control admin access, which players don't need.
4. Give them the username and that temporary password. On their phone they tap **Log in** (top right of any page) and keep "Keep me logged in on this device" ticked, so they stay logged in for a year.
5. Right after logging in for the first time, they're asked to **choose their own password** (the temporary one, then a new one twice). They can't use the scores pages until they do. After that, only they know their password.

## Forgotten password

Admin → **Users** → click the user → **Reset password** (link under the password field). Give them the new temporary one. At their next login they're asked to choose their own password again.

Anyone logged in can also change their own password any time with **Change password** at the top right.

If you ever need to switch the "choose your own password" step off or on for someone: Admin → **Users** → click the user → tick or untick **Must choose a new password at next login** at the bottom → **Save**.

## Take someone's access away

Admin → **Users** → click the user → untick **Active** → **Save**. They can't log in anymore. Changing their password also logs them out on every device.

## Players: one list for all games (shared-004b)

Games belong to **players**, not to login accounts. A player can be a guest without a login. There's one shared list of players in admin under **Accounts → Players**; the "Plays" column shows which games each person appears in.

### One-time: merge the old per-game player lists

Until shared-004b, Yamb, Squash and Sjoelen each had their own player list, so the same person could exist three times. After deploying shared-004b PR 1, merge them in a PythonAnywhere Bash console:

```bash
cd ~/scores_app/yamb_scores
python manage.py merge_players
```

This is a **dry run**: it only prints what it would do and changes nothing. Read it:

- Each line is one person, with the per-game names that will be merged into them. Names are matched ignoring spaces and capitals, so `Milan`, `milan ` and `MILAN` become one person.
- **"Check these look-alike names"** lists names that are *not* merged but look similar (e.g. `Milan` / `Milan B.`). If two of them are really the same person, rename one in admin (in the Yamb, Squash or Sjoelen player list) so the names match, and run the dry run again.
- **"WARNING: these names exist more than once in the SAME game"** means one game has two player records that only differ in capitals or spaces (e.g. Yamb `Milan` and `milan`). They would become one person. If they're really two people, rename one before `--apply`. If they're the same person, tell Claude before shared-004b PR 2 so their games can be combined safely.

When the report looks right:

```bash
python manage.py merge_players --apply
```

It never changes games or scores, and you can safely run it again later. New players added after the deploy are linked automatically.

**Spotted a wrong merge afterwards?** Since shared-004b PR 2 the games point at the shared player directly, and the old per-game lists are hidden. If a game shows the wrong person (for example `Milan` where it should be `Milan B.`), fix that game in admin: **Yamb → Scores** or **Yamb scoresheets**, **Squash → Squash matches**, or **Sjoelen → Sjoelen scores** → open it → choose the right player → **Save**.

### Players in the app (since shared-004b PR 2)

Every game's **Players** page works on the one shared list:

- It shows everyone, the same list in every game, just like the player dropdowns. Stats, leaderboards and head-to-head only show people who played that game.
- **Add** refuses a name that already exists in any game (capitals and spaces don't matter).
- **Edit** changes the name in every game at once. The page says so.
- **Delete** is never refused because the person still has games. It first shows a warning with all their games and asks "Are you sure?". Then:
  - for games where they were the only player, you choose: keep them or remove them;
  - games played with others always stay, with the name on them;
  - the name only disappears completely once it has no games left;
  - a player with a login account always keeps their name, and the account is left alone. Anyone logged in can press Delete, so only you (in admin) or, later, the person themselves (shared-005) can delete an account. Once the account is deleted, the player stays without an account (like Javier).

Delete players there, not in admin: admin refuses to delete a player who still has games, so nothing can be wiped by accident.

### Link a person to their login

Admin → **Accounts → Players** → click the person → choose their account under **Login account** → **Save**. Guests simply have none. Deleting a login account never deletes the player or their games; the link is just cleared.

## Good to know

- Any logged-in user can change any game for now. "Only your own games" comes in shared-004c.
- After 5 wrong passwords, login is paused for a minute (longer if it keeps happening).
- Logging out of the scores app doesn't log you out of the wedding board, and vice versa.
