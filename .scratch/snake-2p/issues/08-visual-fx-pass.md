# 08: Visual FX pass

**What to build:** The game looks the part of a polished title: modern flat/geometric code-drawn rendering on a dark background — rounded Snake segments with subtle gradients (lime green P1, cyan P2), distinct flat Fruit shapes per type, particle bursts on eating, and on Match end the complete losing Snake disintegrates into particles (both Snakes on a TIE) with a ~1-second beat before the result screen. The HUD shows both Player Names with live lengths, and the Power-up star and Auras pulse. All at 60fps.

**Blocked by:** 04 (Match flow & pause), 06 (Power-up).

**Status:** done

- [x] Snakes render as rounded segments with subtle gradients in their colors (lime green P1 / cyan P2); each Fruit type renders as a distinct flat shape.
- [x] Eating a Fruit triggers a particle burst at the Fruit's cell.
- [x] On Match end, the complete losing Snake disintegrates into particles; on a TIE both Snakes disintegrate; the result screen appears after a ~1-second beat.
- [x] The HUD shows both Player Names and live lengths during play.
- [x] The Power-up star and both Auras pulse visibly.
- [x] The game runs at a smooth 60fps with all effects active.
- [x] Headless launch check passes.

---

**Resolved:** implemented directly on `integration` by the orchestrator (`b2db909`) on 2026-12-06 after a subagent start failure. Thirty-three-phase headless smoke check exit 0 (28 prior + 5 FX phases: Fruit kinds seen-and-drawn, eat particles, disintegration-beat timing, tie double-dissolve, named HUD + 25-segment gradient render). Design notes: Fruit kinds live in the logic layer (`Fruit.kind`, uniform rng choice per spawn, defaulted field so hand-built scenarios keep working); the disintegration is a new `DISINTEGRATING` screen between terminal status and RESULT — the loser dissolves in a staggered per-segment particle sweep (both Snakes on a TIE), input ignored during the ~1s beat, result grace intact; eat bursts hook the existing state-diff pass (Fruit's color at the eaten cell); `ParticleSystem` is capped (400) with cached SRCALPHA layers to protect the 60fps budget; the HUD now renders Player Names with live lengths via the shared `_named_lengths_text`. One pre-existing test adjusted: phase 10's frame budget widened by the beat length (the beat is spec'd behavior, not a regression).