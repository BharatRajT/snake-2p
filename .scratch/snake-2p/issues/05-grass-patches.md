# 05: Grass Patches

**What to build:** Each Match, the Arena contains 3–5 translucent, irregular Grass Patches (roughly 5–8 cells across), placed randomly and asymmetrically, never covering the six starting cells. Snake-vs-snake contact on a grass cell is nullified: a Head passes through the opposing Body there, head-on-heads pass through instead of tying, and a head-swap passes through if either cell is grass. Walls are never nullified by grass.

**Blocked by:** 03 (Two-player duel). Deliberately serialized before 06 (Power-up): both tickets edit the same collision-resolution path.

**Status:** ready-for-agent

- [ ] 3–5 irregular Grass Patches render as translucent overlays and are re-randomized every Match.
- [ ] No patch cell coincides with any of the six starting cells.
- [ ] Placement is random and asymmetric per Match (no symmetry requirement).
- [ ] A Head entering a grass cell occupied by the opposing Body passes through without losing.
- [ ] Two Heads meeting on a grass cell pass through each other and the Match continues (no TIE).
- [ ] A head-swap passes through if either of the two cells is grass; otherwise it resolves as head-on (TIE).
- [ ] Wall deaths work normally regardless of grass.
- [ ] Headless launch check passes.