# 09: End-to-end audit & feel tuning

**What to build:** The finished game: a full playthrough from Menu to result and back works with zero defects; the codebase is audited for keyboard-only input (no mouse handling anywhere) and the absence of TODO stubs; the agreed edge-case sweep passes; and speed, colors, and effects are tuned by feel against the spec's tunables.

**Blocked by:** 07 (Audio pass), 08 (Visual FX pass).

**Status:** ready-for-agent

- [ ] A full session works end-to-end: Menu → names → Match → win → result → Menu → a second Match, with no crashes or stuck states.
- [ ] Edge-case sweep passes: head-swap with a grass cell involved, Auras on both Snakes simultaneously, head-on-head while an Aura is active (TIE), 12-char name cap, pause freezing the Power-up timer, Fruit and Power-up spawning on all cell conditions.
- [ ] The codebase contains no mouse input handling and no TODO stubs.
- [ ] All spec tunables (tick rate, Power-up spawn chance, effect/despawn durations, patch count/size, cell size) are adjustable without redesign.
- [ ] Feel tuning applied: movement speed, colors, and effects verified by the user's manual playtest.
- [ ] Every acceptance criterion in the spec is now satisfied by the game.
- [ ] Headless launch check passes.