"""Tunable constants for Snake 2P (spec: Implementation Decisions).

Pure data: importable from both the pygame-free logic layer and the
presentation layer without pulling in pygame.
"""

# Arena geometry — the 91x52-cell playing field (GLOSSARY: Arena).
ARENA_COLUMNS = 91
ARENA_ROWS = 52
CELL_SIZE = 12  # pixels per Arena cell

# Timing — one global tick at ~8 cells/sec; rendering at 60fps.
TICKS_PER_SECOND = 8
FRAMES_PER_SECOND = 60

# Window — fixed, non-resizable ~1100x700: the 91x52 grid at 12px (1092x624)
# plus a HUD strip along the bottom.
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 700

# Power-up — the rare consumable granting temporary opposing-Body passage
# (GLOSSARY: Power-up, Aura). POWERUP_SPAWN_CHANCE is rolled per tick while
# no Power-up is present: 0.2% at 8 ticks/sec works out to roughly one
# appearance per minute of emptiness. Durations are converted to ticks at
# import time, so every Power-up timer lives in the tick domain — and
# freezes for free whenever the game stops pumping ticks (pause).
POWERUP_SPAWN_CHANCE = 0.002
POWERUP_LIFETIME_SECONDS = 10  # vanishes if uneaten
POWERUP_EFFECT_SECONDS = 10    # Aura duration
POWERUP_LIFETIME_TICKS = POWERUP_LIFETIME_SECONDS * TICKS_PER_SECOND
POWERUP_EFFECT_TICKS = POWERUP_EFFECT_SECONDS * TICKS_PER_SECOND