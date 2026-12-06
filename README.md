# Snake 2P

A two-player Snake duel for two humans sharing one Windows machine: two Snakes
duel in a walled 91×52 Arena until one wins or the Match ties.

The full spec lives in `.scratch/snake-2p/spec.md`; `GLOSSARY.md` defines the
normative vocabulary (Arena, Snake, Match, …) used across the codebase.

## Run

```powershell
uv run snake-2p
```

All dependencies are isolated in the project-local `.venv` (managed by uv);
nothing is installed globally. The window is fixed and non-resizable at
1100×700. Esc quits.

Equivalent invocation: `uv run python -m snake2p`.

## Headless launch check

Every ticket is verified by a headless launch (dummy SDL drivers, no window):

```powershell
$env:SDL_VIDEODRIVER = 'dummy'
$env:SDL_AUDIODRIVER = 'dummy'
uv run snake-2p --smoke
```

`--smoke` runs a bounded number of Match ticks, then exits with code 0 — no
crash means the check passed.

## Layout

- `snake2p/logic/` — the game-logic layer: pure, deterministic, **pygame-free**.
  `Match` advances per tick and exposes state; it runs ticks with no window.
- `snake2p/presentation/` — the presentation layer: window, event loop,
  rendering. Reads logic state; never mutates it.
- `snake2p/config.py` — shared tunable constants (no pygame import).