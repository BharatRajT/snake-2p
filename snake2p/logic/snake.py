"""Snake state: the segments and heading of one Player's serpent (GLOSSARY).

A Snake is immutable: every tick the Match derives a new Snake from the old
one, which keeps the logic layer deterministic and side-effect free.
"""

from dataclasses import dataclass, replace
from enum import Enum, auto

from snake2p.logic.arena import Cell

#: A Snake's starting length (spec: Arena & start; GLOSSARY: Snake).
START_LENGTH = 3


class Direction(Enum):
    """The four headings a Snake can move under."""

    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()

    @property
    def delta(self) -> Cell:
        """The ``(column, row)`` offset this heading adds to a Head's cell."""
        return _DELTAS[self]

    @property
    def opposite(self) -> "Direction":
        """The 180-degree reversal of this heading (ignored as steering input)."""
        return _OPPOSITES[self]


_DELTAS: dict[Direction, Cell] = {
    Direction.UP: (0, -1),
    Direction.DOWN: (0, 1),
    Direction.LEFT: (-1, 0),
    Direction.RIGHT: (1, 0),
}

_OPPOSITES: dict[Direction, Direction] = {
    Direction.UP: Direction.DOWN,
    Direction.DOWN: Direction.UP,
    Direction.LEFT: Direction.RIGHT,
    Direction.RIGHT: Direction.LEFT,
}


@dataclass(frozen=True)
class Snake:
    """One Snake in the Arena.

    ``segments`` runs Head-first: ``segments[0]`` is the Head (GLOSSARY:
    Head), the rest are the Body (GLOSSARY: Body). A Head may pass through
    its own Body anywhere, so nothing here treats Body cells as lethal.
    """

    segments: tuple[Cell, ...]
    direction: Direction

    @property
    def head(self) -> Cell:
        """The leading segment; every collision outcome is judged by it."""
        return self.segments[0]

    @property
    def length(self) -> int:
        """The Snake's current length in cells — the Player's score."""
        return len(self.segments)

    @classmethod
    def at_start(cls, column: int, row: int, direction: Direction) -> "Snake":
        """A fresh length-3 Snake with its Head at ``(column, row)``.

        The Body trails behind the Head, opposite the facing direction.
        """
        delta_column, delta_row = direction.delta
        segments = tuple(
            (column - delta_column * offset, row - delta_row * offset)
            for offset in range(START_LENGTH)
        )
        return cls(segments=segments, direction=direction)

    def turned(self, direction: Direction) -> "Snake":
        """The same Snake now heading ``direction`` (no movement yet)."""
        return replace(self, direction=direction)

    def moved_to(self, new_head: Cell, grow: bool) -> "Snake":
        """The Snake after one tick with its Head at ``new_head``.

        The Body follows the old segments; the trailing Body cell is vacated
        unless ``grow`` is set (the Snake ate a Fruit this tick).
        """
        body = self.segments if grow else self.segments[:-1]
        return Snake(segments=(new_head,) + body, direction=self.direction)