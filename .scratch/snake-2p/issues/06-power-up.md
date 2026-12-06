# 06: Power-up

**What to build:** A rare Power-up — a pulsing white-gold star, distinct from every Fruit and both Snakes — appears in the Arena: while none is present, each tick has a 0.2% chance to spawn it on a random empty cell (at most one on the field), and it vanishes after 10 seconds if uneaten. Eating it grants that Snake passage through the opposing Body for 10 real-time seconds, shown as a pulsing Aura in the Snake's own color. Both Snakes can hold Auras independently; the timer freezes while paused. The Aura nullifies body contact only — head-on-head remains a Tie and walls still kill.

**Blocked by:** 03 (Two-player duel), 05 (Grass Patches).

**Status:** done

- [x] The Power-up renders as a pulsing white-gold star, visually distinct from all Fruit types and both Snake colors.
- [x] At most one Power-up exists in the Arena; while none is present, each tick has a 0.2% spawn chance on a random empty cell.
- [x] An uneaten Power-up vanishes after 10 seconds.
- [x] Eating the Power-up grants passage through the opposing Body for 10 real-time seconds without losing.
- [x] The eating Snake glows with a pulsing Aura in its own color for the duration.
- [x] Both Snakes can hold Auras simultaneously and independently.
- [x] While an Aura is active: head-on-head is still a TIE and Wall contact still kills.
- [x] The effect timer and Aura freeze while the game is paused.
- [x] Grass and Aura nullifications coexist without conflict (a grass-cell collision is nullified either way).
- [x] Headless launch check passes.

---

**Resolved:** implemented directly on `integration` by the orchestrator (`404cbc8`) on 2026-12-06 after a subagent start failure. Twenty-four-phase headless smoke check exit 0 (16 prior + 8 power-up phases: spawn via forced rng, lifetime vanish, eat→aura with no growth, aura body passage, aura head-on tie, aura wall death, aura expiry, star/aura render). Semantics notes: lifetime and effect timers live in the TICK DOMAIN (10s = 80 ticks at 8 ticks/sec), so pause freezes them for free via ticket 04's stopped tick pump; eating resolves with movement (the shield arrives in the same tick; eating beats a same-tick vanish); spawn exclusions are snake cells + the Fruit's cell (grass cells valid); Aura nullification stacks with grass in the body-check step (either suffices) and never touches head-on/swap/wall outcomes; power-up state updates resolve only when the Match continues — death freezes the world before they apply.