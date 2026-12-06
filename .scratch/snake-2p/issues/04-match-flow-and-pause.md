# 04: Match flow & pause

**What to build:** The complete keyboard-only journey: a Menu with Start/Quit (Quit closes the app) → a name-entry screen with pre-filled, editable Player Names → the Match → a result screen showing "[Name] WINS!" or "TIE!" with final lengths → any key returns to the Menu for another playthrough. Esc pauses mid-Match with an overlay offering Resume / Quit to menu, freezing everything including timers. Nothing is ever written to disk.

**Blocked by:** 03 (Two-player duel).

**Status:** done

- [x] The game boots to a Menu with Start and Quit, navigable with Up/Down + Enter; Quit closes the app.
- [x] Start opens name entry: fields pre-filled "Player 1" / "Player 2", Tab/Up-Down switches fields, Backspace edits, names capped at 12 chars; confirming the second field starts the Match.
- [x] The result screen shows the winning Player Name (or "TIE!") with final lengths; any key returns to the Menu, and a second full playthrough works.
- [x] Esc during a Match opens a pause overlay (Resume / Quit to menu via Up/Down + Enter); Match state, input, and all timers freeze while paused.
- [x] No mouse input is processed anywhere in the codebase.
- [x] No state is persisted between launches — every boot starts at the Menu with fresh defaults.
- [x] Headless launch check passes.

---

**Resolved:** implemented by a subagent on `ticket/04-match-flow-and-pause` (`377f2c5`, `9e87b7e`, `f70dc2c`), merged into `integration` additively with the Grass Patches work (`b92f49c`); 16-phase smoke check (6 duel + 5 flow + 5 grass) exit 0, plus a real-event live-loop check. Screen state machine lives in the presentation layer (`Screen` enum + `_handle_key` seam shared by the live loop and smoke); the logic layer has a zero-line diff and stays name-agnostic. Judgement calls (documented by the implementer): Enter on the first name field steps to the second; Esc on the Menu quits, Esc on name entry returns to the Menu; names reset to defaults every time name entry opens (no-persistence rule); result lengths use Player Names while the in-match HUD stays P1/P2 until ticket 08; empty names are allowed.