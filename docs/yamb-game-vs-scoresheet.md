# Yamb: "game" vs "scoresheet"

Investigation for backlog item **yamb-003** (December 2026). This report changes no code. It feeds **yamb-004**, **yamb-002** and **shared-008**.

---

## 1. The short answer

- Yamb stores every game **twice**, in two places that don't know about each other.
- **Scoresheet place:** the filled-in sheet (`YambGame` + `YambScoresheet`).
- **Results place:** just the final number per player (`Game` + `Score`). The leaderboard and stats read only this one.
- `YambGame` and `YambScoresheet` are **not** duplicates of each other. One is the game, the other is one player's sheet in it. That part is fine.
- The real problem is that the two places aren't **linked**. That's why editing a sheet records the game again (yamb-004), and why a forgotten second click loses a game (yamb-002).
- **Recommendation:** keep both, and add a link from the scoresheet game to its recorded game. Saving a sheet then records or updates the result itself, in one step.
- Fix **yamb-004 on its own first** (small, no database change). Do the link as one item together with yamb-002. Don't wait for shared-008.

---

## 2. The four records, in plain words

| Record | What it is | Holds |
|---|---|---|
| `Game` | A recorded game | Date and time, notes |
| `Score` | One player's result in a recorded game | Player, final number |
| `YambGame` | A scoresheet session | Created and updated time |
| `YambScoresheet` | One player's filled-in sheet | Player, all 48 boxes, 12 row totals, final score |

The app calculates the row totals and the final score when the sheet is saved, so they are always right for that sheet.

There is also an old `yamb.Player` table. It's frozen since shared-004b and gets removed in a later part of that item. It isn't part of this question.

---

## 3. How a game gets in today

1. Fill in the scoresheet → **Save**. This creates the `YambGame` and `YambScoresheet`s.
2. The app sends you to **New game**, pre-filled with each player's final score.
3. Press **Save** again. This creates a **new** `Game` and `Score`s.

Nothing remembers that step 3 came from step 1.

I checked this on a throwaway local database (never the real one):

| Step | Sheets | Recorded games |
|---|---|---|
| Save a scoresheet | 1 | 0 |
| Save the pre-filled New game | 1 | 1 |
| Edit the sheet, save New game again | 1 | **2** (656 and 556) |
| Type a score on New game by hand | 1 | 3 |
| Delete the scoresheet | 0 | **3** |

So:
- Stopping after step 1 means the game **never reaches the leaderboard** (yamb-002).
- Editing a sheet adds a **second** recorded game, and the old score stays too (yamb-004).
- Deleting a sheet leaves its recorded game behind (new item **yamb-005**).

---

## 4. Where each record is used

### Pages people see

| Page | Reads from |
|---|---|
| Recent games | `Game` / `Score` |
| Leaderboard | `Game` / `Score` |
| Player stats | `Game` / `Score` |
| General stats: scores, charts | `Game` / `Score` |
| General stats: best/worst per row | `YambScoresheet` |
| Scoresheet list and detail | `YambGame` / `YambScoresheet` |
| Dashboard (`/yamb/dashboard/`) | `YambGame` / `YambScoresheet` |

The dashboard has no menu link, and its numbers differ from the leaderboard because it reads the other place (new item **yamb-006**).

### Pages that save data

| Page | Writes |
|---|---|
| New game | `Game` + `Score` (always new) |
| New scoresheet | `YambGame` + `YambScoresheet` |
| Edit scoresheet | `YambScoresheet`, then sends you to New game |
| Delete scoresheet | Deletes the sheet, and the `YambGame` if it was the last sheet |

### Behind the scenes

| Where | Uses |
|---|---|
| Forms | `GameForm` + `ScoreForm` and `YambGameForm` + `YambScoresheetForm` (with the scoring rules) |
| Admin | All four, as four separate entries |
| Players page (who has played) | Both `Score` and `YambScoresheet` |
| Deleting a player | Lists both, so one real game can show twice ("score" and "scoresheet") |

---

## 5. Are YambGame and YambScoresheet duplicates?

**No.** They are a normal "one game, several players" pair:

- one `YambGame` holds one `YambScoresheet` per player
- the same player can't have two sheets in one game

`Game` and `Score` are exactly the same shape. The overlap is **across** the pairs:

| Scoresheet place | Results place |
|---|---|
| `YambGame` | `Game` |
| `YambScoresheet.final_score` | `Score.score` |

They describe the same real game, with no link between them.

The results place still has a real job of its own: games played **on paper** are typed in on New game and have no sheet. So we can't simply delete one place.

---

## 6. Options

| Option | What it means | Verdict |
|---|---|---|
| A. Link them | Results place stays the one truth for stats. A scoresheet game points to its recorded game, and saving the sheet records or updates it. | **Recommended** |
| B. Merge fully | One "game" record, with the sheet details as an optional add-on | Maybe later, in shared-008 |
| C. Leave as is | Only fix the redirects | Bugs keep coming back |

### Why A

- **Small and safe:** one new, empty link field. Old data isn't touched.
- **Stats don't change:** leaderboard and stats keep reading what they read today.
- **Fixes the root cause:** with the link, the app knows "this sheet was already recorded", so edit and delete can keep both places in step.
- **Paper games keep working:** New game stays for hand entry.
- **Doesn't block B:** if shared-008 wants a full merge later, the link makes that move much easier.

### What A looks like for users

- Save a scoresheet → the game is recorded right away. No second page.
- Edit a sheet → the recorded scores update. No new game.
- Delete a sheet → you're asked whether to remove the recorded game too. Nothing disappears without asking.

---

## 7. Risks of the recommendation

| Risk | How to handle it |
|---|---|
| Database change | One new empty field, easy to undo. **Back up the DB before deploying.** |
| Old sheets have no link | They keep working as today. Linking old data is optional and done by hand. |
| Matching old sheets to old games | Only possible by guessing (same players, same score, close in time). So **list** likely matches and duplicates for you to decide. Never change or delete them automatically. |
| Sheets that were never recorded | Already missing from stats today. List them; you decide whether to record them. |
| Can't adjust the score before recording | Today someone *could* change the number on New game. After A, the sheet's score is recorded as-is. To correct it, edit the sheet. |
| Recorded date | Today it's the moment of the second click. After A, it's when the sheet is saved. That's slightly earlier, and no big deal. |
| Player-delete page | It should show a linked game once, not twice. Include this in the same item. |
| Clash with shared-004b | 004b parts 3–4 still change the yamb database. Do the link **after** 004b is finished. |
| Rollback | Undoing the change removes only the link. Games, scores and sheets stay. |
| Links and URLs | All page names stay the same. The New game page stays for paper games. |

---

## 8. What this means for the other items

### yamb-004 (editing records the game twice)

**Fix it on its own, now.** Don't fold it into shared-008.

- It corrupts the leaderboard every time someone corrects a sheet, and shared-008 is far off (after 004b, c and d).
- The quick fix needs **no database change**: after editing a sheet, go back to the sheet instead of New game, with a short message: "Recorded score not changed. Fix it on Recent games if needed."
- That meets yamb-004's "or the user is clearly told" criterion.
- Its "list existing duplicates" criterion stays as written (list only, no deleting).
- The proper "edit updates the recorded score" fix comes with the link (next item).

### yamb-002 (submit straight from the scoresheet)

**This is where the link gets built.** Recording straight from the sheet needs it anyway. Suggested scope:

- add the link
- saving a sheet records the game
- editing a sheet updates the recorded scores
- deleting a sheet asks about the recorded game (closes **yamb-005**)

That's probably two PRs: first the link plus recording on save, then edit and delete. Do it after shared-004b.

### shared-008 (score entry overhaul)

- Start from "scoresheet game linked to recorded game". Its scope is still open.
- Decide there whether a full merge (option B) is worth it, and whether the admin should show Yamb as one entry instead of four.
- If shared-008 starts before yamb-002 is done, fold yamb-002 into it as its first slice. Don't do both.

---

## 9. New backlog items from this investigation

| Item | What |
|---|---|
| **yamb-005** | Deleting a scoresheet leaves its recorded game on the leaderboard |
| **yamb-006** | The unlinked dashboard page shows different numbers from the leaderboard |

The general stats page also makes many small database queries for the "best/worst per row" table. That's already covered by **shared-003** (statistics speed), so it has no new item.

---

## 10. Words used

- **Record / table:** a kind of thing the database stores, like a sheet in a spreadsheet.
- **Link:** a field that says "this belongs to that one", like a cell that points to a row in another sheet.
- **Migration:** a small script that changes the database's layout when a new version is deployed.
- **Admin:** Django's built-in back-office pages (`/admin/`).
