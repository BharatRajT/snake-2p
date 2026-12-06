"""The Fruit: the single food item in the Arena (GLOSSARY).

Exactly one Fruit is present at any time, spawning on a uniformly random
empty cell (spec: Fruit). The Fruit's random type (banana, apple, ...) is
presentation-only polish and arrives with a later ticket; the logic only
tracks where the Fruit is.
"""

import random
from dataclasses import dataclass

from snake2p.logic.arena import Arena, Cell


@dataclass(frozen=True)
class Fruit:
    """The one Fruit currently in the Arena, identified by its cell."""

    cell: Cell

    @classmethod
    def spawn(cls, rng: random.Random, arena: Arena, occupied: frozenset[Cell]) -> "Fruit":
        """Place a new Fruit on a uniformly random empty cell.

        ``occupied`` holds every cell a Snake currently covers; those cells
        (and nothing else) are excluded. Grass Patches and cells adjacent to
        a Head are valid Fruit cells (spec: Fruit), so they are not excluded
        here — and no Grass Patches exist yet anyway.
        """
        empty = [cell for cell in arena.cells() if cell not in occupied]
        return cls(cell=rng.choice(empty))