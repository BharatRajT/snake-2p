# 03: Two-player duel

**What to build:** Two humans share one keyboard: P1 (W/A/S/D) and P2 (arrow keys) each control a Snake starting at length 3 on their own side facing the other. Both Snakes move simultaneously on one global tick, and the full collision rules decide the Match: touching the opposing Body loses, head-on-head is a Tie, a head-swap counts as head-on, own-Body passage is free, walls kill — with an on-screen winner/TIE announcement and final lengths at Match end.

**Blocked by:** 02 (Single-Snake core loop).

**Status:** done

- [x] Both Snakes start at length 3 on opposing sides facing each other (P1 left facing right, P2 right facing left); one global tick moves both simultaneously at ~8 cells/sec.
- [x] P1 = W/A/S/D, P2 = arrow keys; 180° reversals are ignored for both.
- [x] A Head touching the opposing Body makes that Snake lose and the opponent win.
- [x] Head-on-head in the same tick (including a head-swap exchanging cells) kills both Snakes → TIE.
- [x] A Head touching a Wall kills that Snake → opponent wins.
- [x] A Head passing through its own Body never ends the Match.
- [x] At Match end, the winner's identity or "TIE" is announced on screen with both final lengths.
- [x] Headless launch check passes.

---

**Resolved:** implemented directly on `integration` by the orchestrator (`3281430`) on 2026-12-06 after three subagent attempts failed to start (infra flakiness; fallback plan). Six-phase headless smoke check exit 0 (steering / wall death / restart / body-touch win / head-on tie / head-swap tie) plus a 7-point throwaway logic sanity run, all passing. Semantics notes: collisions resolve against post-move candidate Bodies (neck included); a Head entering a cell whose tail vacates it this tick survives unless the opponent ate (grown tail still occupies it); both Snakes dying by any combination of causes → TIE; death freezes the world before growth/respawn.