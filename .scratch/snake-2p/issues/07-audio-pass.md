# 07: Audio pass

**What to build:** Every action in the game has a sound: menu move/select, Player Name confirm, eating a Fruit, Power-up pickup sparkle, Snake death, the win jingle, and the tie tone. All SFX are procedurally synthesized at build/run time — no licensed or external asset files — and tuned to feel snappy rather than grating.

**Blocked by:** 04 (Match flow & pause), 06 (Power-up).

**Status:** ready-for-agent

- [ ] Distinct synthesized SFX play for each moment: menu move, menu select, name confirm, eat, Power-up pickup, death, win, tie.
- [ ] No external audio asset files exist in the repo — all sounds are generated procedurally.
- [ ] Audio initializes cleanly in both normal and headless (dummy driver) launches.
- [ ] SFX playback never blocks or desyncs the tick loop.
- [ ] Headless launch check passes.