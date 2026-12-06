# Spec: Snake 2P — two-player Snake duel

Status: ready-for-agent

## Problem Statement

Two humans sharing one Windows machine want to face off in a Snake game with nothing but a keyboard — no network play, no accounts, no saved state. The game must feel polished and fun — colorful, animated, with sound — and the build must be handable to an implementing agent from unambiguous, agent-ready requirements.

## Solution

A native desktop game (Python + pygame-ce, launched via `uv run`) with a keyboard-only flow: Menu → Player Name entry → Match → result → back to Menu. Two Snakes duel in a 91×52 walled Arena containing a single Fruit, randomly placed Grass Patches that nullify snake-vs-snake collisions, and a rare Power-up granting 10 seconds of opposing-Body passage with a visible Aura. A Match ends in a win or a Tie, announced after the losing Snake(s) disintegrate. Polish — visuals, particles, SFX — is core scope, not stretch.

## User Stories

1. As a player, I want a main menu with Start and Quit when the game launches, so that I can choose what to do.
2. As a player, I want to navigate every screen with the keyboard alone (arrows + Enter), so that no mouse is ever needed.
3. As a player, I want Quit to close the game, so that I can exit cleanly.
4. As a player, I want Start to take me to a name-entry screen, so that I'm identified during play.
5. As a player, I want the name fields pre-filled ("Player 1" / "Player 2"), so that I can start immediately or edit them.
6. As a player, I want to edit my Player Name with the keyboard (type, Backspace, Tab/Up-Down to switch fields, max 12 chars), so that I can set a custom name.
7. As a player, I want the Match to start once both names are confirmed, so that play begins.
8. As a player, I want the result to show the winner (or TIE) with final lengths, so that I know the outcome and the score.
9. As a player, I want any key on the result to return me to the menu, so that we can play again immediately.
10. As a player, I want no saved state anywhere, so that every launch starts fresh from the menu.
11. As a player, I want a large walled Arena (91×52 cells), so that there's room to roam and flank.
12. As a player, I want solid Walls that kill on contact, so that the arena boundary has consequences.
13. As a player, I want my Snake to start at length 3 on my side facing the opponent, so that the start is symmetric and fair.
14. As a player, I want both Snakes to move simultaneously at a constant ~8 cells/sec, so that the pace is predictable.
15. As a player, I want my own controls (P1 = W/A/S/D, P2 = arrow keys), so that two people share one keyboard comfortably.
16. As a player, I want 180° reversal inputs ignored, so that I can't die by an accidental U-turn.
17. As a player, I want a HUD showing both Player Names and live lengths, so that I can track the score during play.
18. As a player, I want exactly one Fruit in the Arena at all times, so that there's always a target.
19. As a player, I want the Fruit to be a random fun type (banana, apple, bunch of grapes, pineapple, cherry, watermelon slice), so that the Arena looks colorful.
20. As a player, I want eating a Fruit to grow my Snake by 1, so that length is my score.
21. As a player, I want the next Fruit to respawn immediately after one is eaten, so that the Arena is never empty.
22. As a player, I want eating to trigger an SFX and a particle burst, so that it feels satisfying.
23. As a player, I want 3–5 translucent Grass Patches (5–8 cells across) placed randomly each Match and never covering the starting cells, so that every Match has a fresh layout.
24. As a player, I want snake-vs-snake contact on a Grass Patch to be nullified, so that I can slip through my opponent's Body there.
25. As a player, I want head-on encounters on grass to pass through instead of tying, so that the Match continues.
26. As a player, I want grass to never protect me from Walls, so that boundary danger stays absolute.
27. As a player, I want a rare Power-up to appear about once a minute (0.2% per tick while none is present, at most one in the Arena), so that it's a special event, not a routine.
28. As a player, I want an uneaten Power-up to vanish after 10 seconds, so that it stays rare and tempting.
29. As a player, I want the Power-up to look like a pulsing white-gold star, so that I can distinguish it from every Fruit and both Snakes at a glance.
30. As a player, I want eating the Power-up to let me pass through the opposing Body for 10 seconds, so that I can break a trap or force a play.
31. As a player, I want my Snake to glow with a pulsing aura in its own color while the effect is active, so that everyone can see the timer at a glance.
32. As a player, I want the aura timer to run in real time and freeze when the game pauses, so that pausing doesn't burn my effect.
33. As a player, I want both Snakes to be able to hold auras independently, so that effects can stack dramatically.
34. As a player, I want my Head touching the opponent's Body (off grass, no aura) to make me lose, so that positioning matters.
35. As a player, I want to pass through my own Body, so that tight coils are survivable.
36. As a player, I want head-on-head contact away from grass to kill both Snakes and produce a TIE, so that mutual ramming is punished.
37. As a player, I want a head-swap (exchanging cells in one tick) to count as head-on — a tie, unless either cell is grass — so that edge cases resolve consistently.
38. As a player, I want the aura to nullify body contact only — head-on stays a tie and walls still kill mid-aura — so that the Power-up is powerful but not invulnerability.
39. As a player, I want the complete losing Snake to disintegrate into particles when the Match ends (both Snakes on a Tie), so that death feels dramatic.
40. As a player, I want a ~1-second beat after the disintegration before the result screen, so that the moment lands.
41. As a player, I want a single-round Match (no best-of), so that each game is quick and the menu loop keeps things moving.
42. As a player, I want Esc to pause with an overlay offering Resume / Quit to menu, so that I can take a break mid-Match.
43. As a player, I want everything to freeze while paused, so that nothing moves or times out behind my back.
44. As a player, I want SFX for every action (menu move/select, name confirm, eat, Power-up sparkle, death, win jingle, tie tone), so that the game feels alive.
45. As a player, I want a modern flat/geometric colorful look at 60fps on a dark background with distinct snake colors (lime green vs cyan), so that the game is a joy to look at.
46. As the project owner, I want each build step verified by a headless launch that doesn't crash, so that regressions are caught without a test suite.

## Implementation Decisions

- **Stack & runtime**: Python with pygame-ce; all dependencies isolated in a project-local `.venv` managed by uv; a single entry point launched via `uv run` (per AGENTS.md). Target: Windows 11 x64.
- **Window**: native, fixed-size ≈1100×700 (91×52 cells at ~12px plus HUD), non-resizable, 60fps.
- **Architecture**: two layers behind one structural seam — a pure, deterministic, pygame-free game-logic layer (Arena grid, Grass Patch generation, Snake state, Fruit spawning, Power-up spawning/effects, tick & collision resolution, match state machine) and a presentation layer (screens, rendering, particles, SFX, input mapping). The logic layer advances per tick and exposes state; rendering reads it.
- **Input**: keyboard only — no mouse handling anywhere in the codebase. P1 = W/A/S/D, P2 = arrow keys; menu, name-entry, and pause navigation via arrows + Enter (Tab switches name fields, Esc pauses, Backspace edits). 180° reversals are ignored.
- **Tick model**: one global tick at ~8 cells/sec; both Snakes move and all outcomes resolve simultaneously per tick. Death outcomes resolve before growth/respawn within the same tick.
- **Arena & start**: 91×52 cells bounded by solid Walls; each Snake starts at length 3 on its own side facing the other (P1 left facing right, P2 right facing left); a Head touching a Wall dies.
- **Fruit**: exactly one in the Arena at all times, spawning on a uniformly random empty cell (grass cells and adjacency to Heads allowed); random type from banana, apple, bunch of grapes, pineapple, cherry, watermelon slice; eating grows the eater by 1 and immediately respawns the next Fruit.
- **Grass Patches**: 3–5 irregular patches per Match, each roughly 5–8 cells across, placed randomly and asymmetrically (fairness symmetry was deliberately rejected: both Snakes roam the whole Arena for the Fruit), never covering the six starting cells, re-randomized each Match. A snake-vs-snake collision whose cell is a Grass Patch is nullified: head-to-body passes through, head-on-head passes through (not a Tie). A head-swap passes through if either of the two cells is grass; otherwise a swap counts as head-on. Walls are never nullified by grass.
- **Power-up**: at most one in the Arena; while none is present, each tick has a 0.2% chance to spawn it on a random empty cell (≈ once a minute); it vanishes after 10 seconds if uneaten. Eating it lets that Snake pass through the opposing Body for 10 real-time seconds (the timer freezes while paused), shown as a pulsing Aura in the Snake's own color. The effect nullifies opposing-Body contact only: head-on-head remains a Tie and Walls still kill while an Aura is active. Both Snakes can hold Auras independently.
- **Collisions & outcomes**: Head → Wall = dies, opponent wins. Head → opposing Body (not on grass, no Aura) = the touching Snake loses, opponent wins. Head → own Body = passes through, no death. Head-on-head off grass = both die → Tie. Single round per Match.
- **Screens & flow**: Menu (Start / Quit; Quit closes the app) → name entry (fields pre-filled "Player 1" / "Player 2", max 12 chars) → Match → result ("[Player Name] WINS!" or "TIE!" with final lengths) → any key → Menu. No persistent state of any kind: nothing is written to disk; every launch begins at the Menu with fresh defaults.
- **Pause**: Esc toggles a pause overlay (Resume / Quit to menu via Up/Down + Enter); the Match freezes completely, including Power-up timers.
- **Presentation**: modern flat/geometric code-drawn art on a dark background (no external asset files); rounded segments with subtle gradients; lime green P1 vs cyan P2; particle burst on eating; on Match end the complete losing Snake disintegrates into particles (both Snakes on a Tie), followed by a ~1-second beat before the result screen; the Power-up renders as a pulsing white-gold star distinct from every Fruit and Snake color; the HUD shows both Player Names with live lengths.
- **Audio**: SFX only for v1, procedurally synthesized (generated WAVs — no licensed assets): menu move/select, Player Name confirm, eat, Power-up sparkle, death, win jingle, tie tone. Background music is out of scope for v1.
- **Quality bar (AGENTS.md)**: no TODO stubs in production paths; every ticket ends with a build + headless launch verification (dummy video/audio drivers).

## Testing Decisions

- **No automated test suite** — an explicit user decision: the game is simple enough that the user will fix issues directly.
- Automated verification is a single seam: the app's **headless launch** (dummy video/audio drivers) via `uv run`, exercising logic + rendering init + screen loop without a window; it must not crash. This runs after every ticket per AGENTS.md.
- Manual playtest by the user is the only other verification surface, especially for polish.
- If tests are ever added, they must drive the logic layer's public surface (tick in → state out) and never poke at rendering — the logic/presentation split exists to make that possible.
- Prior art: none — the repo is greenfield.

## Out of Scope

- Automated unit/integration tests.
- Background music.
- Mouse support of any kind (keyboard-only is a hard requirement).
- Gamepad support.
- Persistent state: high scores, saved names, settings.
- Single-player/AI mode, network play, split-screen.
- Special Fruit types, difficulty settings, speed ramps or acceleration.
- Resizable, fullscreen, or multi-monitor window modes.
- Packaging into a standalone .exe / installer (the game runs via uv).

## Further Notes

- The vocabulary in `GLOSSARY.md` is normative: Arena, Grass Patch, Fruit, Power-up, Aura, Match, Tie, etc. should be used in code identifiers, tickets, and issues.
- Tunable numbers (safe to change without redesign): tick rate (~8/sec), Power-up spawn chance (0.2%/tick), effect and despawn durations (10s), Grass Patch count/size (3–5 × 5–8 cells), cell size (~12px).
- Expected pace: crossing the 91-cell Arena takes ~11s at 8 cells/sec; a Match typically runs a few minutes.
- The repo currently has no commits; the first ticket establishes the project skeleton (uv project, pygame-ce, entry point, headless smoke run).
- Provenance: every rule above was settled through a three-round grilling session and a confirmed seam sketch; the two late amendments — complete-Snake disintegration on death/Tie and strict keyboard-only input — are incorporated.