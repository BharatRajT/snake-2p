"""The Match state machine — the logic layer's public surface.

One round of play (GLOSSARY: Match). The presentation layer pumps tick() at
TICKS_PER_SECOND; everything a Match needs to advance lives here, pygame-free.

Two Snakes duel (spec: Two-player duel): index 0 is Player 1, index 1 is
Player 2. Tick model (spec: Implementation Decisions): one global tick at
~8 cells/sec; both Snakes move and all outcomes resolve simultaneously per
tick. Death outcomes resolve before growth/respawn: when a Match ends, the
world freezes at its pre-tick positions.

Simultaneous resolution (spec: Collisions & outcomes), in order:
1. Walls — a Head whose next cell leaves the grid dies.
2. Head-on — both Heads entering the same cell die (a TIE).
3. Swap — Heads exchanging cells die (a TIE); it counts as head-on.
4. Body — a Head entering a cell of the opposing Snake's post-move Body
   (its neck included) dies; the opposing Snake wins. A Head entering the
   cell the opposing Body's trailing segment vacates this tick survives
   when the opponent did not eat (the cell is empty at tick end); if the
   opponent ate, the grown trailing segment still occupies it and the touch
   is lethal. The touch is also nullified when the collision cell is a
   Grass Patch or when the touching Snake's Aura is active (see below).
A Head passing through its own Body is never lethal. If both Snakes die in
the same tick by any combination of causes, the Match is a TIE.

Grass Patches nullify the snake-vs-snake causes on the collision cell (spec:
Grass Patches): head-to-body on grass passes through; head-on on grass passes
over each other instead of tying; a swap passes through when either of its two
cells is grass — including the incidental Body contact of the exchange. Walls
are never nullified.

Power-up (GLOSSARY): at most one lies in the Arena. While none is present,
each tick rolls POWERUP_SPAWN_CHANCE to place one on a uniformly random
empty cell (grass cells are valid; snake cells and the Fruit's cell are
excluded); it vanishes after POWERUP_LIFETIME_SECONDS if uneaten. A Head
landing on it eats it — eating resolves with movement, so the Aura is active
from that same tick (the shield arrives in time), and a Head on the vanishing
cell wins over the vanish. The eater's Aura lasts POWERUP_EFFECT_SECONDS: it
nullifies opposing-Body contact ONLY (stacking with grass — either
nullification suffices); head-on remains a TIE and walls still kill mid-Aura.
Both snakes hold Auras independently. Power-up state updates resolve only
when the Match continues: death freezes the world before they apply.
"""

import random
from dataclasses import dataclass, field
from enum import Enum, auto

from snake2p.config import (
    POWERUP_EFFECT_TICKS,
    POWERUP_LIFETIME_TICKS,
    POWERUP_SPAWN_CHANCE,
)
from snake2p.logic.arena import Arena, Cell
from snake2p.logic.fruit import Fruit
from snake2p.logic.grass import generate_grass
from snake2p.logic.snake import Direction, Snake

#: Column of Player 1's starting Head; Player 2 mirrors it on the right
#: side. Both Snakes start on their own side facing across the Arena
#: (spec: Arena & start). The row is the vertical middle.
START_COLUMN = 3


class MatchStatus(Enum):
    """Where the Match is in its lifecycle."""

    RUNNING = auto()
    """Play is live: every tick moves the Snakes and resolves outcomes."""

    PLAYER_1_WINS = auto()
    """Player 2's Snake died (Wall or opposing Body); the world is frozen."""

    PLAYER_2_WINS = auto()
    """Player 1's Snake died (Wall or opposing Body); the world is frozen."""

    TIE = auto()
    """Both Snakes died in the same tick (head-on, swap, or any other
    combination of causes); the world is frozen. No Player wins."""


@dataclass
class Match:
    """One round of play.

    Owns the Arena, the two dueling Snakes (index 0 is Player 1, index 1 is
    Player 2), the single Fruit, the Match's Grass Patches, any Power-up in
    the Arena with its countdown, the per-snake Aura countdowns, and the
    status. ``tick()`` advances everything by one tick; ``steer()`` queues a
    heading for the next tick. State is only ever mutated through these two
    methods and the ``new()`` factory.
    """

    arena: Arena
    snakes: list[Snake]
    fruit: Fruit
    status: MatchStatus = MatchStatus.RUNNING
    tick_count: int = 0
    rng: random.Random = field(default_factory=random.Random, repr=False)
    pending_directions: list[Direction | None] = field(default_factory=list)
    #: The Grass Patches of this Match (GLOSSARY): cells where snake-vs-snake
    #: contact does not end the Match. Empty by default so hand-built
    #: scenarios stay simple. Deliberately last: later tickets append their
    #: fields here without shifting positional constructor arguments.
    grass: frozenset[Cell] = frozenset()
    #: The Power-up currently in the Arena (GLOSSARY), if any, by cell.
    #: At most one exists at a time.
    powerup: Cell | None = None
    #: Ticks remaining before an uneaten Power-up vanishes.
    powerup_ticks: int = 0
    #: Remaining Aura ticks per snake (GLOSSARY: Aura), by index. An active
    #: Aura lets that Snake pass through the opposing Body. Independent.
    aura_ticks: tuple[int, int] = (0, 0)

    @classmethod
    def new(cls, rng: random.Random | None = None) -> "Match":
        """Start a fresh Match: two Snakes at length 3 on opposing sides,
        facing each other (P1 left facing right, P2 right facing left), with
        Grass Patches generated across the Arena.

        ``rng`` may be injected for deterministic runs (headless checks);
        by default a fresh random source is used.
        """
        arena = Arena()
        rng = rng if rng is not None else random.Random()
        row = arena.rows // 2
        snakes = [
            Snake.at_start(START_COLUMN, row, Direction.RIGHT),
            Snake.at_start(arena.columns - 1 - START_COLUMN, row, Direction.LEFT),
        ]
        occupied = frozenset(cell for snake in snakes for cell in snake.segments)
        return cls(
            arena=arena,
            snakes=snakes,
            fruit=Fruit.spawn(rng, arena, occupied),
            rng=rng,
            pending_directions=[None, None],
            grass=generate_grass(rng, arena, occupied),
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

    def occupied_cells(self) -> frozenset[Cell]:
        """Every cell the two Snakes currently cover (Heads and Bodies).

        The exclusion set for Fruit and Power-up spawns (spec: Fruit — a
        "uniformly random empty cell"; Power-up — a "random empty cell").
        """
        return frozenset(
            cell for snake in self.snakes for cell in snake.segments
        )

    def tick(self) -> None:
        """Advance the Match by one tick (~1/8 s of play at 8 ticks/sec).

        A finished Match does nothing: the world stops until a fresh Match
        replaces it.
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

        new_heads: list[Cell] = []
        for snake in turned_snakes:
            head_column, head_row = snake.head
            delta_column, delta_row = snake.direction.delta
            new_heads.append((head_column + delta_column, head_row + delta_row))

        # Power-up eating resolves WITH movement: the Aura is active from
        # this same tick (the shield arrives in time), and a Head on the
        # vanishing cell wins over the vanish.
        powerup_eaten = -1
        if self.powerup is not None:
            for index, new_head in enumerate(new_heads):
                if new_head == self.powerup:
                    powerup_eaten = index
                    break
        aura_active = [ticks > 0 for ticks in self.aura_ticks]
        if powerup_eaten >= 0:
            aura_active[powerup_eaten] = True

        # Candidate post-move Snakes (growth included when a Head is on the
        # Fruit's cell). Collisions resolve against these — where each Body
        # actually ends up at tick end.
        ate = [new_head == self.fruit.cell for new_head in new_heads]
        candidates = [
            snake.moved_to(new_head, grow)
            for snake, new_head, grow in zip(turned_snakes, new_heads, ate)
        ]

        # Death outcomes resolve first (spec); each cause marks the Snakes
        # that die this tick.
        died = [False, False]

        # 1. Walls: a Head leaving the grid has touched a Wall. Never
        # nullified by grass or Aura.
        for index, new_head in enumerate(new_heads):
            if not self.arena.contains(new_head):
                died[index] = True

        # Grass nullification (spec: Grass Patches): the collision CELL
        # decides whether a snake-vs-snake event happens at all.
        def on_grass(cell: Cell) -> bool:
            return cell in self.grass

        # 2. Head-on: both Heads entering the same cell. On grass they pass
        # over each other — nullified, the Match continues; otherwise both
        # die (a TIE). An Aura NEVER nullifies this: it covers Body contact
        # only (spec: Power-up).
        passed_through = False
        if new_heads[0] == new_heads[1]:
            if on_grass(new_heads[0]):
                passed_through = True
            else:
                died[0] = died[1] = True

        # 3. Swap: Heads exchanging cells counts as head-on. When either of
        # the two cells is grass the exchange passes through — including the
        # incidental Body contact of the swap; otherwise both die.
        elif (
            new_heads[0] == turned_snakes[1].head
            and new_heads[1] == turned_snakes[0].head
        ):
            if on_grass(new_heads[0]) or on_grass(new_heads[1]):
                passed_through = True
            else:
                died[0] = died[1] = True

        # 4. Body: a Head entering the opposing Snake's post-move Body
        # (neck included) dies — unless the collision cell is grass, or the
        # touching Snake's Aura is active (grass and Aura stack: either
        # nullification suffices). Own-Body passage is never lethal, so only
        # cross-Snakes are checked.
        if not passed_through:
            for index, other in enumerate((1, 0)):
                if (
                    not died[index]
                    and not on_grass(new_heads[index])
                    and not aura_active[index]
                    and new_heads[index] in candidates[other].segments[1:]
                ):
                    died[index] = True

        if any(died):
            # Death before growth/respawn/Power-up updates: the world
            # freezes at its pre-tick positions. Both dead -> TIE; one dead
            # -> the other Player wins.
            if died[0] and died[1]:
                self.status = MatchStatus.TIE
            else:
                self.status = (
                    MatchStatus.PLAYER_2_WINS if died[0] else MatchStatus.PLAYER_1_WINS
                )
            return

        # No deaths: apply the move, growth, and the Fruit's immediate
        # respawn on a uniformly random empty cell — the Arena is never
        # empty (spec: Fruit).
        self.snakes = candidates
        if any(ate):
            # The respawn excludes Snake cells AND the Power-up's cell —
            # symmetric with the Power-up spawn, which excludes the Fruit's
            # cell (spec: Fruit — a uniformly random EMPTY cell).
            occupied = self.occupied_cells()
            if self.powerup is not None:
                occupied = occupied | {self.powerup}
            self.fruit = Fruit.spawn(self.rng, self.arena, occupied)

        # Power-up state updates (only reached when the Match continues):
        # eating clears it, the lifetime counts down, Auras tick down (the
        # eater's Aura arms at full duration), and a fresh Power-up rolls
        # while the Arena holds none.
        if powerup_eaten >= 0:
            self.powerup = None
            self.powerup_ticks = 0
        elif self.powerup is not None:
            self.powerup_ticks -= 1
            if self.powerup_ticks <= 0:
                self.powerup = None
        self.aura_ticks = tuple(
            POWERUP_EFFECT_TICKS if index == powerup_eaten else max(0, ticks - 1)
            for index, ticks in enumerate(self.aura_ticks)
        )
        if self.powerup is None and self.rng.random() < POWERUP_SPAWN_CHANCE:
            occupied = self.occupied_cells() | {self.fruit.cell}
            empty = [cell for cell in self.arena.cells() if cell not in occupied]
            if empty:
                self.powerup = self.rng.choice(empty)
                self.powerup_ticks = POWERUP_LIFETIME_TICKS