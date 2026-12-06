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
1100×700. The game is keyboard-only — no mouse is used anywhere. Every launch
begins at the Menu with fresh defaults; nothing (names, scores, settings) is
ever written to disk.

### Screens & controls

- **Menu** — Start / Quit, navigated with Up/Down and confirmed with Enter.
  Quit (or Esc) closes the game.
- **Name entry** — two fields pre-filled "Player 1" / "Player 2". Type to edit
  (max 12 characters), Backspace deletes, Tab or Up/Down switches fields,
  Enter on the first field steps to the second, and Enter on the second field
  starts the Match. Esc goes back to the Menu.
- **Match** — W/A/S/D steer Player 1's Snake (lime green), the arrow keys
  steer Player 2's (cyan). 180° reversals are ignored. Translucent Grass
  Patches scatter across the Arena each Match: snake-vs-snake contact on a
  grass cell passes through without ending the Match.
- **Power-up** — a pulsing white-gold star appears at random (roughly once a
  minute; it vanishes after 10 seconds if uneaten). Eating it lets your Snake
  pass through the opposing Body for 10 seconds under a glowing own-color
  Aura. The Aura nullifies body contact only — head-on still ties and walls
  still kill.
- **Pause** — Esc during a Match opens a pause overlay (Resume / Quit to
  menu, Up/Down + Enter; Esc also resumes). Everything freezes while paused:
  no ticks, no steering. Quit to menu abandons the Match.
- **Result** — the winning Player Name (or TIE!) with both final lengths.
  After a short grace period, any key returns to the Menu for another
  playthrough.

Equivalent invocation: `uv run python -m snake2p`.

## Polish & FX

Modern flat/geometric code-drawn visuals on a dark background (60fps, no
external assets): rounded Snake segments with a subtle gradient toward the
Head, six Fruit kinds (banana, apple, bunch of grapes, pineapple, cherry,
watermelon slice) each drawn as a distinct flat shape, particle bursts on
eating, and a pulsing white-gold Power-up star with own-color Aura halos.
When a Match ends, the complete losing Snake disintegrates into particles
(both Snakes on a TIE) and the result appears after a ~1-second beat. The
HUD shows both Player Names with live lengths.

## Audio

Every sound is procedurally synthesized at run time — the repo contains
zero audio asset files. The set: menu move/select, Player Name confirm,
eat, Power-up sparkle, death, win jingle, and tie tone. `snake2p/audio/synth.py`
(pure stdlib) generates them as 16-bit mono WAVs; `snake2p/presentation/sfx.py`
plays them through `pygame.mixer` and degrades to silence when no audio
device exists.

## Headless launch check

Every ticket is verified by a headless launch (dummy SDL drivers, no window):

```powershell
$env:SDL_VIDEODRIVER = 'dummy'
$env:SDL_AUDIODRIVER = 'dummy'
uv run snake-2p --smoke
```

`--smoke` runs a scripted headless check — the duel (two-Snake steering, wall
death, fresh Match, body-touch win, head-on tie, head-swap tie), the full
screen flow (Menu → name entry → Match, the pause freeze, quit to menu,
result → menu, and a second playthrough), the grass checks (patch generation,
body/head-on/swap passage on grass, and wall-vs-grass), the Power-up checks
(spawn, lifetime, eating, aura body passage, aura head-on tie, aura wall
death, aura expiry, and star/aura rendering), the audio checks (synthesis,
headless mixer, trigger wiring, and the no-asset sweep), and the visual-FX
checks (Fruit kinds, eat particles, the disintegration beat, the named HUD,
and long-snake rendering) — rendering every frame, then exits with code 0.
No crash and no failed assertion means the check passed.

## Layout

- `snake2p/logic/` — the game-logic layer: pure, deterministic, **pygame-free**.
  `Match` advances per tick and exposes state; it runs ticks with no window.
  Player Names never reach this layer.
- `snake2p/presentation/` — the presentation layer: window, screen flow
  (Menu → name entry → Match ↔ Paused → Result → Menu), rendering, and all
  key handling (`App._handle_key`, which the smoke run drives directly).
  Reads logic state; never mutates it.
- `snake2p/config.py` — shared tunable constants (no pygame import).