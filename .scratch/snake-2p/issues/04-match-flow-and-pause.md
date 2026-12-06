# 04: Match flow & pause

**What to build:** The complete keyboard-only journey: a Menu with Start/Quit (Quit closes the app) → a name-entry screen with pre-filled, editable Player Names → the Match → a result screen showing "[Name] WINS!" or "TIE!" with final lengths → any key returns to the Menu for another playthrough. Esc pauses mid-Match with an overlay offering Resume / Quit to menu, freezing everything including timers. Nothing is ever written to disk.

**Blocked by:** 03 (Two-player duel).

**Status:** ready-for-agent

- [ ] The game boots to a Menu with Start and Quit, navigable with Up/Down + Enter; Quit closes the app.
- [ ] Start opens name entry: fields pre-filled "Player 1" / "Player 2", Tab/Up-Down switches fields, Backspace edits, names capped at 12 chars; confirming the second field starts the Match.
- [ ] The result screen shows the winning Player Name (or "TIE!") with final lengths; any key returns to the Menu, and a second full playthrough works.
- [ ] Esc during a Match opens a pause overlay (Resume / Quit to menu via Up/Down + Enter); Match state, input, and all timers freeze while paused.
- [ ] No mouse input is processed anywhere in the codebase.
- [ ] No state is persisted between launches — every boot starts at the Menu with fresh defaults.
- [ ] Headless launch check passes.