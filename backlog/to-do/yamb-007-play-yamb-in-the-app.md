# Play a Yamb game inside the app

**Epic:** Play Yamb in the app · **First step of that epic** (the dice roller)

### Who
- Yamb players who want to play without real dice

### What
- Today the app only records Yamb games played with real dice and paper. You can't play without dice.

### Why
- You can play anywhere, and a game played in the app is recorded automatically, so no score goes missing.

### Acceptance Criteria (ideas, to shape when picked)
- [ ] **Step 1: dice roller.** Five dice, keep the ones you want, up to three rolls per turn. Saves nothing. Works well on a phone.
- [ ] **Step 2: solo game.** The dice roller next to the scoresheet: after each turn you pick a box, and the app checks the box is allowed under the rules (yamb-001 rules page) and fills in the score.
- [ ] **Step 3: record it.** A finished game is recorded like any other game, so it appears in leaderboards and statistics (needs the scoresheet ↔ recorded game link from yamb-002).
- [ ] **Step 4 (maybe): pass and play.** Several players take turns on one phone.
- [ ] Rolls happen on the server (or are checked there), so a recorded score can be trusted.

### Notes
- You start it from Yamb → **New game**, as a third choice next to "Final scores" and "Scoresheet" (owner, 2026-12-12).
- Stay on PythonAnywhere: no live connections between phones (no websockets), so playing together on separate phones is out of scope for now.
- Decide when picked: are games played in the app marked as such in the statistics?
