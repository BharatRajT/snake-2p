# 08: Visual FX pass

**What to build:** The game looks the part of a polished title: modern flat/geometric code-drawn rendering on a dark background — rounded Snake segments with subtle gradients (lime green P1, cyan P2), distinct flat Fruit shapes per type, particle bursts on eating, and on Match end the complete losing Snake disintegrates into particles (both Snakes on a Tie) with a ~1-second beat before the result screen. The HUD shows both Player Names with live lengths, and the Power-up star and Auras pulse. All at 60fps.

**Blocked by:** 04 (Match flow & pause), 06 (Power-up).

**Status:** ready-for-agent

- [ ] Snakes render as rounded segments with subtle gradients in their colors (lime green P1 / cyan P2); each Fruit type renders as a distinct flat shape.
- [ ] Eating a Fruit triggers a particle burst at the Fruit's cell.
- [ ] On Match end, the complete losing Snake disintegrates into particles; on a TIE both Snakes disintegrate; the result screen appears after a ~1-second beat.
- [ ] The HUD shows both Player Names and live lengths during play.
- [ ] The Power-up star and both Auras pulse visibly.
- [ ] The game runs at a smooth 60fps with all effects active.
- [ ] Headless launch check passes.