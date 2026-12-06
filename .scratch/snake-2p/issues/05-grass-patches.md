# 05: Grass Patches

**What to build:** Each Match, the Arena contains 3–5 translucent, irregular Grass Patches (roughly 5–8 cells across), placed randomly and asymmetrically, never covering the six starting cells. Snake-vs-snake contact on a grass cell is nullified: a Head passes through the opposing Body there, head-on-heads pass through instead of tying, and a head-swap passes through if either cell is grass. Walls are never nullified.

**Blocked by:** 03 (Two-player duel). Deliberately serialized before 06 (Power-up): both tickets edit the same collision-resolution path.

**Status:** done

- [x] 3–5 irregular Grass Patches render as translucent overlays and are re-randomized every Match.
- [x] No patch cell coincides with any of the six starting cells.
- [x] Placement is random and asymmetric per Match (no symmetry requirement).
- [x] A Head entering a grass cell occupied by the opposing Body passes through without losing.
- [x] Two Heads meeting on a grass cell pass through each other and the Match continues (no TIE).
- [x] A head-swap passes through if either of the two cells is grass; otherwise it resolves as head-on (TIE).
- [x] Wall deaths work normally regardless of grass.
- [x] Headless launch check passes.

---

**Resolved:** implemented directly on `integration` by the orchestrator (`c4036b2`) on 2026-12-06 after two subagent start failures. Eleven-phase headless smoke check exit 0 (six duel phases + grass generation + four grass passage/wall scenarios). Semantics notes: the collision CELL decides nullification; head-on on grass passes over with no deaths (movement applies); a swap passes through when either cell is grass, including the incidental Body contact of the exchange; walls are never nullified. Generation: random-walk blobs, "5–8 cells across" interpreted as the widest bounding-box dimension (documented in `grass.py`); seeds kept far apart so patches never merge; fully rng-deterministic per seed.