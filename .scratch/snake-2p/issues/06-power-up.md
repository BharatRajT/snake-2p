# 06: Power-up

**What to build:** A rare Power-up — a pulsing white-gold star, distinct from every Fruit and both Snakes — appears in the Arena: while none is present, each tick has a 0.2% chance to spawn it on a random empty cell (at most one on the field), and it vanishes after 10 seconds if uneaten. Eating it grants that Snake passage through the opposing Body for 10 real-time seconds, shown as a pulsing Aura in the Snake's own color. Both Snakes can hold Auras independently; the timer freezes while paused. The Aura nullifies body contact only — head-on-head remains a Tie and walls still kill.

**Blocked by:** 03 (Two-player duel), 05 (Grass Patches).

**Status:** ready-for-agent

- [ ] The Power-up renders as a pulsing white-gold star, visually distinct from all Fruit types and both Snake colors.
- [ ] At most one Power-up exists in the Arena; while none is present, each tick has a 0.2% spawn chance on a random empty cell.
- [ ] An uneaten Power-up vanishes after 10 seconds.
- [ ] Eating the Power-up grants passage through the opposing Body for 10 real-time seconds without losing.
- [ ] The eating Snake glows with a pulsing Aura in its own color for the duration.
- [ ] Both Snakes can hold Auras simultaneously and independently.
- [ ] While an Aura is active: head-on-head is still a TIE and Wall contact still kills.
- [ ] The effect timer and Aura freeze while the game is paused.
- [ ] Grass and Aura nullifications coexist without conflict (a grass-cell collision is nullified either way).
- [ ] Headless launch check passes.