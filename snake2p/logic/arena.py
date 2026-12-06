"""The Arena: the grid the Snakes duel on (GLOSSARY)."""

from dataclasses import dataclass

from snake2p.config import ARENA_COLUMNS, ARENA_ROWS


@dataclass(frozen=True)
class Arena:
    """The playing field, measured in cells.

    Skeleton scope: the 91x52 dimensions. Cell contents (Grass Patches,
    Fruit, Power-ups) and Wall collision arrive with later tickets.
    """

    columns: int = ARENA_COLUMNS
    rows: int = ARENA_ROWS