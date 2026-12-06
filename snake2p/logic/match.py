"""The Match state machine — the logic layer's public surface.

One round of play (GLOSSARY: Match). The presentation layer pumps tick() at
TICKS_PER_SECOND; everything a Match needs to advance lives here, pygame-free.

Tick model (spec: Implementation Decisions): one global tick at ~8 cells/sec;
all Snakes move and all outcomes resolve simultaneously per tick. Death
outcomes resolve before growth/respawn within the same tick.
"""

import random
from dataclasses import dataclass, field
from enum import Enum, auto

from snake2p.logic.arena import Arena, Cell
from snake2p.logic.fruit import Fruit
from snake2p.logic.snake import Direction, Snake

#: Column of the single Snake's starting Head; the Snake starts on its own
#: side facing across the Arena (spec: Arena & start). The row is the
#: vertical middle. Ticket 03 adds the second Snake on the mirrored side.
START_COLUMN = 3


class MatchStatus(Enum):
    """Where the Match is in its lifecycle."""

    RUNNING = auto()
    """Play is live: every tick moves the Snakes and resolves outcomes."""

    GAME_OVER = auto()
    """The run has ended (a Head touched a Wall); the world is frozen until
    the presentation layer starts a fresh Match on a keypress."""


@dataclass
class Match:
    """One round of play.

    Owns the Arena, the per-Player Snakes (index 0 is Player 1), the single
    Fruit, and the Match status. ``tick()`` advances everything by one tick;
    ``steer()`` queues a heading for the next tick. State is only ever
    mutated through these two methods and the ``new()`` factory.
    """

    arena: Arena
    snakes: list[Snake]
    fruit: Fruit
    status: MatchStatus = MatchStatus.RUNNING
    tick_count: int = 0
    rng: random.Random = field(default_factory=random.Random, repr=False)
    pending_directions: list[Direction | None] = field(default_factory=list)

    @classmethod
    def new(cls, rng: random.Random | None = None) -> "Match":
        """Start a fresh Match: one Snake at length 3 on the left, facing right.

        ``rng`` may be injected for deterministic runs (headless checks);
        by default a fresh random source is used.
        """
        arena = Arena()
        rng = rng if rng is not None else random.Random()
        snakes = [Snake.at_start(START_COLUMN, arena.rows // 2, Direction.RIGHT)]
        occupied = frozenset(cell for snake in snakes for cell in snake.segments)
        return cls(
            arena=arena,
            snakes=snakes,
            fruit=Fruit.spawn(rng, arena, occupied),
            rng=rng,
            pending_directions=[None],
        )

    def steer(self, player: int, direction: Direction) -> None:
        """Queue ``direction`` for Snake ``player``'s next tick.

        180-degree reversal inputs are ignored (spec: Input): a heading is
        rejected when it is the opposite of the Snake's current heading, or
        of a heading already queued this tick.
        """
        if self.status is not MatchStatus.RUNNING:
            return
        snake = self.snakes[player]
        queued = self.pending_directions[player]
        reference = queued if queued is not None else snake.direction
        if direction is reference.opposite:
            return
        self.pending_directions[player] = direction

    def tick(self) -> None:
        """Advance the Match by one tick (~1/8 s of play at 8 ticks/sec).

        A frozen Match (GAME_OVER) does nothing: the world stops until a
        fresh Match replaces it.
        """
        if self.status is not MatchStatus.RUNNING:
            return
        self.tick_count += 1

        # Apply queued steering, then compute every Head's next cell.
        turned_snakes = [
            snake.turned(self.pending_directions[index] or snake.direction)
            for index, snake in enumerate(self.snakes)
        ]
        self.pending_directions = [None] * len(self.snakes)

        # Death outcomes resolve first: a Head leaving the grid has touched a
        # Wall, the run ends immediately, and nothing moves, grows or respawns.
        new_heads: list[Cell] = []
        for snake in turned_snakes:
            head_column, head_row = snake.head
            delta_column, delta_row = snake.direction.delta
            new_head = (head_column + delta_column, head_row + delta_row)
            if not self.arena.contains(new_head):
                self.status = MatchStatus.GAME_OVER
                return
            new_heads.append(new_head)

        # Eating: a Head on the Fruit's cell grows that Snake by 1. A Head
        # passing through its own Body is never lethal (spec: Collisions),
        # so no Body check happens here.
        ate = [new_head == self.fruit.cell for new_head in new_heads]
        self.snakes = [
            snake.moved_to(new_head, grow)
            for snake, new_head, grow in zip(turned_snakes, new_heads, ate)
        ]

        # The Fruit respawns immediately after being eaten, on a uniformly
        # random empty cell — the Arena is never empty (spec: Fruit).
        if any(ate):
            occupied = frozenset(cell for snake in self.snakes for cell in snake.segments)
            self.fruit = Fruit.spawn(self.rng, self.arena, occupied)