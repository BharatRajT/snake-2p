# 02: Single-Snake core loop

**What to build:** Launching goes straight into a Match (dev shortcut — no menu yet): one Snake steered with W/A/S/D moves across the Arena at a constant ~8 cells/sec, a single Fruit is visible in the Arena, eating it grows the Snake by 1 and immediately respawns the next Fruit, and hitting a Wall ends the run with a restartable game-over state.

**Blocked by:** 01 (Project skeleton & headless smoke run).

**Status:** ready-for-agent

- [ ] The Snake starts at length 3 and moves one cell per tick at a constant ~8 cells/sec.
- [ ] W/A/S/D steer the Snake; 180° reversal inputs are ignored.
- [ ] Exactly one Fruit is present at all times on a random empty cell; eating it grows the Snake by 1 and the Fruit respawns immediately elsewhere.
- [ ] A Head touching a Wall ends the run; a keypress starts a fresh run.
- [ ] A Head passing through the Snake's own Body never ends the run.
- [ ] Rendering is flat and minimal for now (shapes/colors refined by ticket 08).
- [ ] Headless launch check passes.