# 01: Project skeleton & headless smoke run

**What to build:** The game exists and boots: launching via uv opens a native fixed-size window showing the dark Arena background sized for the 91×52 grid, the tick loop runs, and Esc quits cleanly. The logic/presentation seam is established — a pygame-free game-logic layer that can advance ticks without a window, and a presentation layer on top — and the headless launch check passes.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] `uv run` from the repo root launches the game, with all dependencies isolated in the project-local `.venv` (nothing installed globally).
- [ ] The window shows a dark Arena background sized for a 91×52 grid (~1100×700), fixed and non-resizable.
- [ ] The game loop runs and Esc quits cleanly with no errors.
- [ ] The headless launch check (dummy video/audio drivers) completes without crashing — the automated verification that every subsequent ticket must also pass.
- [ ] The codebase is split into a pygame-free game-logic layer and a presentation layer; the logic layer can run ticks with no window present.
- [ ] No TODO stubs exist anywhere in the project.