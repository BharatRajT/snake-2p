"""The App: owns the pygame window and the loop that drives the logic layer."""

import random

import pygame

from snake2p.config import (
    ARENA_ROWS,
    FRAMES_PER_SECOND,
    TICKS_PER_SECOND,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from snake2p.logic.arena import Arena
from snake2p.logic.fruit import Fruit
from snake2p.logic.match import Match, MatchStatus
from snake2p.logic.snake import START_LENGTH, Direction, Snake
from snake2p.presentation.renderer import Renderer

# Bounded number of Match ticks for the headless smoke run (--smoke).
SMOKE_TICKS = 16
# Fixed seed so the smoke run's Fruit placement is deterministic.
SMOKE_SEED = 20261206
# Steering cycles for the smoke run: consecutive headings are never opposites,
# so every steer lands, and each cycle keeps its Snake looping in a small
# safe area near its start, clear of the Walls.
SMOKE_STEER_CYCLE_P1 = (Direction.DOWN, Direction.RIGHT, Direction.UP, Direction.LEFT)
SMOKE_STEER_CYCLE_P2 = (Direction.UP, Direction.LEFT, Direction.DOWN, Direction.RIGHT)

# Frames of a finished Match before a keypress restarts the duel. Without
# this grace, a held steering key (SDL auto-repeat) would restart the instant
# the Match ends, before the player can see the result.
RESTART_GRACE_FRAMES = 30

# Player 1 steers with W/A/S/D, Player 2 with the arrow keys (spec: Input).
KEY_TO_DIRECTION_P1: dict[int, Direction] = {
    pygame.K_w: Direction.UP,
    pygame.K_a: Direction.LEFT,
    pygame.K_s: Direction.DOWN,
    pygame.K_d: Direction.RIGHT,
}
KEY_TO_DIRECTION_P2: dict[int, Direction] = {
    pygame.K_UP: Direction.UP,
    pygame.K_LEFT: Direction.LEFT,
    pygame.K_DOWN: Direction.DOWN,
    pygame.K_RIGHT: Direction.RIGHT,
}


class App:
    """Runs one launch of Snake 2P: window, event loop, tick pump.

    The logic layer (Match) advances at TICKS_PER_SECOND; rendering reads its
    state every frame. W/A/S/D steer Player 1's Snake and the arrow keys
    steer Player 2's; Esc (and closing the window) quits cleanly; any
    keypress on a finished Match starts a fresh duel.
    """

    def __init__(self, smoke: bool = False) -> None:
        self._smoke = smoke
        self._match = Match.new()
        self._match_over_age = 0
        # Player Names are presentation-only (ticket 04); the logic layer
        # never sees them. The name-entry screen and result overlay use
        # these defaults until the flow lands.
        self._player_names = ["Player 1", "Player 2"]

    def run(self) -> int:
        pygame.init()
        # Fixed-size window: RESIZABLE is deliberately not set (spec: Window).
        screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Snake 2P")
        clock = pygame.time.Clock()
        renderer = Renderer(screen)

        try:
            if self._smoke:
                self._run_smoke(renderer, clock)
            else:
                self._run_live(renderer, clock)
        finally:
            pygame.quit()

        if self._smoke:
            print(
                f"Snake 2P headless smoke run OK: "
                f"all phases passed at {WINDOW_WIDTH}x{WINDOW_HEIGHT}"
            )
        return 0

    def _run_live(self, renderer: Renderer, clock: pygame.time.Clock) -> None:
        """The real-time loop: event handling plus the 8Hz tick pump."""
        tick_interval = 1.0 / TICKS_PER_SECOND
        tick_accumulator = 0.0
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        # Pause overlay (spec: Pause) arrives with ticket 04;
                        # until then Esc quits cleanly.
                        running = False
                    elif self._match.status is not MatchStatus.RUNNING:
                        # A keypress starts a fresh duel once the grace
                        # period has elapsed.
                        if self._match_over_age >= RESTART_GRACE_FRAMES:
                            self._restart()
                    elif event.key in KEY_TO_DIRECTION_P1:
                        self._match.steer(0, KEY_TO_DIRECTION_P1[event.key])
                    elif event.key in KEY_TO_DIRECTION_P2:
                        self._match.steer(1, KEY_TO_DIRECTION_P2[event.key])

            frame_seconds = clock.tick(FRAMES_PER_SECOND) / 1000.0
            tick_accumulator += frame_seconds
            while tick_accumulator >= tick_interval:
                self._match.tick()
                tick_accumulator -= tick_interval

            if self._match.status is not MatchStatus.RUNNING:
                self._match_over_age += 1
            else:
                self._match_over_age = 0

            renderer.draw(self._match, self._player_names)
            pygame.display.flip()

    def _run_smoke(self, renderer: Renderer, clock: pygame.time.Clock) -> None:
        """Scripted headless check of the duel (the AGENTS.md seam).

        Phases: two-Snake steering, wall death -> opponent wins, restart,
        body-touch -> win, head-on -> TIE, head-swap -> TIE. Each phase
        prints a checkpoint; a failed assertion crashes the run (non-zero
        exit).
        """
        # Phase 1 — steering: both Snakes cycle through safe local loops
        # near their starts, clear of the Walls and of each other.
        self._match = Match.new(rng=random.Random(SMOKE_SEED))
        for step in range(SMOKE_TICKS):
            self._match.steer(
                0, SMOKE_STEER_CYCLE_P1[step % len(SMOKE_STEER_CYCLE_P1)]
            )
            self._match.steer(
                1, SMOKE_STEER_CYCLE_P2[step % len(SMOKE_STEER_CYCLE_P2)]
            )
            self._match.tick()
            renderer.draw(self._match, self._player_names)
            pygame.display.flip()
            clock.tick(FRAMES_PER_SECOND)
        assert self._match.status is MatchStatus.RUNNING
        assert all(snake.length >= START_LENGTH for snake in self._match.snakes)
        print(
            f"snake2p smoke: steering OK "
            f"({SMOKE_TICKS} ticks, lengths "
            f"{self._match.snakes[0].length}/{self._match.snakes[1].length})"
        )

        # Phase 2 — wall death: Player 1 steers up into the top Wall while
        # Player 2 loops safely; the Match must end PLAYER_2_WINS and freeze.
        for step in range(ARENA_ROWS + 2):
            if self._match.status is not MatchStatus.RUNNING:
                break
            self._match.steer(0, Direction.UP)
            self._match.steer(
                1, SMOKE_STEER_CYCLE_P2[step % len(SMOKE_STEER_CYCLE_P2)]
            )
            self._match.tick()
            renderer.draw(self._match, self._player_names)
            pygame.display.flip()
            clock.tick(FRAMES_PER_SECOND)
        assert self._match.status is MatchStatus.PLAYER_2_WINS
        frozen_heads = [snake.head for snake in self._match.snakes]
        self._match.tick()
        assert [snake.head for snake in self._match.snakes] == frozen_heads
        print(
            f"snake2p smoke: wall death OK "
            f"(PLAYER_2_WINS at tick {self._match.tick_count})"
        )

        # Phase 3 — restart: the same path a keypress takes on a finished
        # Match; both fresh Snakes run straight across the Arena without
        # meeting.
        self._restart()
        assert self._match.status is MatchStatus.RUNNING
        assert self._match.tick_count == 0
        assert all(snake.length == START_LENGTH for snake in self._match.snakes)
        for _ in range(SMOKE_TICKS):
            self._match.tick()
            renderer.draw(self._match, self._player_names)
            pygame.display.flip()
            clock.tick(FRAMES_PER_SECOND)
        assert self._match.status is MatchStatus.RUNNING
        print(f"snake2p smoke: restart OK (fresh Match ran {SMOKE_TICKS} ticks)")

        # Phase 4 — body touch: Player 1's Head steps onto Player 2's Body;
        # Player 2 wins.
        self._match = self._scenario(
            [
                Snake.at_start(21, 9, Direction.DOWN),
                Snake.at_start(20, 10, Direction.LEFT),
            ],
            (5, 5),
        )
        self._match.tick()
        assert self._match.status is MatchStatus.PLAYER_2_WINS
        renderer.draw(self._match, self._player_names)
        pygame.display.flip()
        print("snake2p smoke: body-touch win OK (PLAYER_2_WINS)")

        # Phase 5 — head-on: both Heads enter the same cell -> TIE.
        self._match = self._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(12, 10, Direction.LEFT),
            ],
            (50, 40),
        )
        self._match.tick()
        assert self._match.status is MatchStatus.TIE
        renderer.draw(self._match, self._player_names)
        pygame.display.flip()
        print("snake2p smoke: head-on tie OK (TIE)")

        # Phase 6 — head swap: adjacent Heads exchanging cells counts as
        # head-on -> TIE.
        self._match = self._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(11, 10, Direction.LEFT),
            ],
            (50, 40),
        )
        self._match.tick()
        assert self._match.status is MatchStatus.TIE
        renderer.draw(self._match, self._player_names)
        pygame.display.flip()
        print("snake2p smoke: head-swap tie OK (TIE)")

    @staticmethod
    def _scenario(snakes: list[Snake], fruit_cell: tuple[int, int]) -> Match:
        """A hand-built Match for a deterministic collision scenario.

        The Fruit is parked far from the scripted action so eating cannot
        interfere; the rng is seeded for reproducibility.
        """
        return Match(
            arena=Arena(),
            snakes=snakes,
            fruit=Fruit(cell=fruit_cell),
            rng=random.Random(SMOKE_SEED),
            pending_directions=[None] * len(snakes),
        )

    def _restart(self) -> None:
        """Start a fresh Match — what a keypress on a finished Match does."""
        self._match = Match.new()
        self._match_over_age = 0