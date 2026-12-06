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