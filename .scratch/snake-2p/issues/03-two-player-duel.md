# 03: Two-player duel

**What to build:** Two humans share one keyboard: P1 (W/A/S/D) and P2 (arrow keys) each control a Snake starting at length 3 on their own side facing the other. Both Snakes move simultaneously on one global tick, and the full collision rules decide the Match: touching the opposing Body loses, head-on-head is a Tie, a head-swap counts as head-on, own-Body passage is free, walls kill — with an on-screen winner/TIE announcement and final lengths at Match end.

**Blocked by:** 02 (Single-Snake core loop).

**Status:** ready-for-agent

- [ ] Both Snakes start at length 3 on opposing sides facing each other (P1 left facing right, P2 right facing left); one global tick moves both simultaneously at ~8 cells/sec.
- [ ] P1 = W/A/S/D, P2 = arrow keys; 180° reversals are ignored for both.
- [ ] A Head touching the opposing Body makes that Snake lose and the opponent win.
- [ ] Head-on-head in the same tick (including a head-swap exchanging cells) kills both Snakes → TIE.
- [ ] A Head touching a Wall kills that Snake → opponent wins.
- [ ] A Head passing through its own Body never ends the Match.
- [ ] At Match end, the winner's identity or "TIE" is announced on screen with both final lengths.
- [ ] Headless launch check passes.