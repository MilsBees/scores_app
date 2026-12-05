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

## Good to know

- Any logged-in user can change any game for now. "Only your own games" comes in shared-004c.
- After 5 wrong passwords, login is paused for a minute (longer if it keeps happening).
- Logging out of the scores app doesn't log you out of the wedding board, and vice versa.
