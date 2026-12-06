# 07: Audio pass

**What to build:** Every action in the game has a sound: menu move/select, Player Name confirm, eating a Fruit, Power-up pickup sparkle, Snake death, the win jingle, and the tie tone. All SFX are procedurally synthesized at build/run time — no licensed or external asset files — and tuned to feel snappy rather than grating.

**Blocked by:** 04 (Match flow & pause), 06 (Power-up).

**Status:** done

- [x] Distinct synthesized SFX play for each moment: menu move, menu select, name confirm, eat, Power-up pickup, death, win, tie.
- [x] No external audio asset files exist in the repo — all sounds are generated procedurally.
- [x] Audio initializes cleanly in both normal and headless (dummy driver) launches.
- [x] Audio never blocks or desyncs the tick loop.
- [x] Headless launch check passes.

---

**Resolved:** implemented directly on `integration` by the orchestrator (`1516f57`) on 2026-12-06 after a subagent start failure. Twenty-eight-phase headless smoke check exit 0 (24 prior + 4 audio phases: synthesis validity/uniqueness, headless mixer init+playback under the dummy driver, trigger wiring via a recording SfxPlayer, repo-wide no-audio-file sweep). Design notes: `snake2p/audio/synth.py` is pure stdlib (16-bit mono WAVs from attack/decay tones and sweeps — menu move 880Hz blip; select/confirm two-step risers; eat rising glup; sparkle three-note shimmer; death descending wail; win C-E-G-C fanfare; tie neutral pair); `snake2p/presentation/sfx.py` wraps pygame.mixer with graceful degradation to silence when no audio device exists; match events (eat, sparkle, death+win/tie) are detected by per-frame state diffing in a dedicated `_play_match_audio()` so they survive screen-flow restructuring; a silent Power-up vanish fires nothing; baseline snapshot at match start prevents phantom events.