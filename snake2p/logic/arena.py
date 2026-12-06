"""The Arena: the grid the Snakes duel on (GLOSSARY)."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import TypeAlias

from snake2p.config import ARENA_COLUMNS, ARENA_ROWS

#: One Arena cell, as a ``(column, row)`` pair. Columns run left-to-right
#: (0 .. ARENA_COLUMNS - 1), rows top-to-bottom (0 .. ARENA_ROWS - 1).
Cell: TypeAlias = tuple[int, int]


@dataclass(frozen=True)
class Arena:
    """The playing field, measured in cells.

    The Arena is bounded by solid Walls (GLOSSARY: Wall): a Head that would
    leave the grid has touched a Wall. Cell contents (Grass Patches, Fruit,
    Power-ups) are owned by the Match; Grass Patches are generated per Match
    (see snake2p/logic/grass.py) and the Power-up arrives with ticket 06.
    """

    columns: int = ARENA_COLUMNS
    rows: int = ARENA_ROWS

    def contains(self, cell: Cell) -> bool:
        """True when ``cell`` lies inside the Arena, i.e. clear of the Walls."""
        column, row = cell
        return 0 <= column < self.columns and 0 <= row < self.rows

    def cells(self) -> Iterator[Cell]:
        """Iterate every cell of the Arena, row by row."""
        for row in range(self.rows):
            for column in range(self.columns):
                yield (column, row)