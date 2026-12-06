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
1100×700. W/A/S/D steer Player 1's Snake (lime green), the arrow keys steer
Player 2's (cyan). Translucent Grass Patches scatter across the Arena each
Match: snake-vs-snake contact on a grass cell passes through without ending
the Match. When the Match ends — a winner or a TIE — the result is
shown with both final lengths, and any keypress starts a fresh duel. Esc
quits.

Equivalent invocation: `uv run python -m snake2p`.

## Headless launch check

Every ticket is verified by a headless launch (dummy SDL drivers, no window):

```powershell
$env:SDL_VIDEODRIVER = 'dummy'
$env:SDL_AUDIODRIVER = 'dummy'
uv run snake-2p --smoke
```

`--smoke` runs a scripted headless check of the duel — two-Snake steering,
wall death, restart, body-touch win, head-on tie, head-swap tie — rendering
every frame, then exits with code 0. No crash and no failed assertion means
the check passed.

## Layout

- `snake2p/logic/` — the game-logic layer: pure, deterministic, **pygame-free**.
  `Match` advances per tick and exposes state; it runs ticks with no window.
- `snake2p/presentation/` — the presentation layer: window, event loop,
  rendering. Reads logic state; never mutates it.
- `snake2p/config.py` — shared tunable constants (no pygame import).