"""The Fruit: the single food item in the Arena (GLOSSARY).

Exactly one Fruit is present at any time, spawning on a uniformly random
empty cell (spec: Fruit). Every Fruit also carries a kind — banana, apple,
bunch of grapes, pineapple, cherry, watermelon slice — chosen uniformly at
random per spawn: presentation-only variety for visual fun (spec: Fruit).
The logic tracks WHERE and WHAT; rendering decides how it looks.
"""

import random
from dataclasses import dataclass

from snake2p.logic.arena import Arena, Cell

#: The Fruit kinds a spawn can carry (spec: Fruit — "banana, apple, bunch
#: of grapes, pineapple, cherry, watermelon slice").
FRUIT_TYPES: tuple[str, ...] = (
    "banana",
    "apple",
    "grapes",
    "pineapple",
    "cherry",
    "watermelon",
)


@dataclass(frozen=True)
class Fruit:
    """The one Fruit currently in the Arena: its cell and its kind."""

    cell: Cell
    #: One of FRUIT_TYPES; defaulted so hand-built scenarios stay simple.
    kind: str = "apple"

    @classmethod
    def spawn(cls, rng: random.Random, arena: Arena, occupied: frozenset[Cell]) -> "Fruit":
        """Place a new Fruit on a uniformly random empty cell with a random kind.

        ``occupied`` holds every cell a Snake currently covers; those cells
        (and nothing else) are excluded. Grass Patches and cells adjacent to
        a Head are valid Fruit cells (spec: Fruit), so they are not excluded
        here.
        """
        empty = [cell for cell in arena.cells() if cell not in occupied]
        return cls(cell=rng.choice(empty), kind=rng.choice(FRUIT_TYPES))