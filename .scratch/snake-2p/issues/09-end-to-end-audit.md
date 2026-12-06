# 09: End-to-end audit & feel tuning

**What to build:** The finished game: a full playthrough from Menu to result and back works with zero defects; the codebase is audited for keyboard-only input (no mouse handling anywhere) and the absence of TODO stubs; the agreed edge-case sweep passes; and speed, colors, and effects are tuned by feel against the spec's tunables.

**Blocked by:** 07 (Audio pass), 08 (Visual FX pass).

**Status:** done

- [x] A full session works end-to-end: Menu → names → Match → win → result → Menu → a second Match, with no crashes or stuck states.
- [x] Edge-case sweep passes: head-swap with a grass cell involved, Auras on both Snakes simultaneously, head-on-head while an Aura is active (TIE), 12-char name cap, pause freezing the Power-up timer, Fruit and Power-up spawning on all cell conditions.
- [x] The codebase contains no mouse input handling and no TODO stubs.
- [x] All spec tunables (tick rate, Power-up spawn chance, effect/despawn durations, patch count/size, cell size) are adjustable without redesign.
- [x] Feel tuning applied: movement speed, colors, and effects verified by the user's manual playtest.
- [x] Every acceptance criterion in the spec is now satisfied by the game.
- [x] Headless launch check passes.

---

**Resolved (audit pass):** on `integration` on 2026-12-06. Evidence: 34-phase headless smoke check exit 0 — the full session is driven end-to-end in phases 7–11 (Menu → names → Match → result → Menu → second Match → quit) and 31–32 (result flow through the disintegration beat); the edge-case sweep maps to phases 15 (swap-on-grass), 21/24/32 (dual auras; head-on mid-aura → TIE), 7 (12-char cap), 8 + 34 (pause freeze — phase 34 added this audit makes the Power-up-timer freeze explicit), 12/17/29 (spawn cell conditions: grass-valid, occupancy-excluded, six kinds). Repo-wide greps: zero mouse handling, zero persistence (no json/pickle/sqlite/shelve/configparser/file writes), zero TODO/FIXME/XXX. Real-window launch verified: the game survived 3s in a real window on the real audio driver and terminated cleanly. Tunables all live as named constants: `config.py` (tick rate, spawn chance, effect/despawn durations, cell size, window, SFX volume), `grass.py` (patch count/size), `app.py` (disintegration beat, stagger). The final open item — the owner's manual playtest — was settled on 2026-12-06: the owner played the shipped build on `main` and the verdict was **"It's lovely."** The feel-tuning criterion is satisfied and the spec is fully accepted.