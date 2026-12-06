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
from snake2p.logic.match import Match, MatchStatus
from snake2p.logic.snake import START_LENGTH, Direction
from snake2p.presentation.renderer import Renderer

# Bounded number of Match ticks for the headless smoke run (--smoke).
SMOKE_TICKS = 16
# Fixed seed so the smoke run's Fruit placement is deterministic.
SMOKE_SEED = 20261206
# Steering cycle for the smoke run: consecutive headings are never opposites,
# so every steer lands and the Snake loops near its start, clear of the Walls.
SMOKE_STEER_CYCLE = (Direction.DOWN, Direction.RIGHT, Direction.UP, Direction.LEFT)

# Frames of game-over before a keypress restarts the run. Without this grace,
# a held steering key (SDL auto-repeat) would restart the instant the run
# ends, before the player can see that it ended.
RESTART_GRACE_FRAMES = 30

# Player 1 steers with W/A/S/D (spec: Input). Arrow keys belong to Player 2
# and arrive with the two-player ticket.
KEY_TO_DIRECTION: dict[int, Direction] = {
    pygame.K_w: Direction.UP,
    pygame.K_a: Direction.LEFT,
    pygame.K_s: Direction.DOWN,
    pygame.K_d: Direction.RIGHT,
}


class App:
    """Runs one launch of Snake 2P: window, event loop, tick pump.

    The logic layer (Match) advances at TICKS_PER_SECOND; rendering reads its
    state every frame. W/A/S/D steer the single Snake; Esc (and closing the
    window) quits cleanly; any keypress on the game-over state starts a fresh
    run.
    """

    def __init__(self, smoke: bool = False) -> None:
        self._smoke = smoke
        self._match = Match.new()
        self._game_over_age = 0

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
                f"{self._match.tick_count} ticks rendered at "
                f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}"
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
                        # Skeleton scope: Esc quits cleanly; the pause overlay
                        # (spec: Pause) arrives with a later ticket.
                        running = False
                    elif self._match.status is MatchStatus.GAME_OVER:
                        # A keypress starts a fresh run (ticket 02), once the
                        # grace period has elapsed.
                        if self._game_over_age >= RESTART_GRACE_FRAMES:
                            self._restart()
                    elif event.key in KEY_TO_DIRECTION:
                        self._match.steer(0, KEY_TO_DIRECTION[event.key])

            frame_seconds = clock.tick(FRAMES_PER_SECOND) / 1000.0
            tick_accumulator += frame_seconds
            while tick_accumulator >= tick_interval:
                self._match.tick()
                tick_accumulator -= tick_interval

            if self._match.status is MatchStatus.GAME_OVER:
                self._game_over_age += 1
            else:
                self._game_over_age = 0

            renderer.draw(self._match)
            pygame.display.flip()

    def _run_smoke(self, renderer: Renderer, clock: pygame.time.Clock) -> None:
        """Scripted headless check of the core loop (the AGENTS.md seam).

        Drives one Match through steering, wall death and restart with no
        real keyboard input, rendering every frame. Each phase prints a
        checkpoint; a failed assertion crashes the run (non-zero exit).
        """
        # Phase 1 — steering: cycle through all four headings; 180-degree
        # reversals would be ignored, and the cycle never contains one.
        self._match = Match.new(rng=random.Random(SMOKE_SEED))
        for step in range(SMOKE_TICKS):
            self._match.steer(0, SMOKE_STEER_CYCLE[step % len(SMOKE_STEER_CYCLE)])
            self._match.tick()
            renderer.draw(self._match)
            pygame.display.flip()
            clock.tick(FRAMES_PER_SECOND)
        assert self._match.status is MatchStatus.RUNNING
        assert self._match.snakes[0].length >= START_LENGTH
        print(
            f"snake2p smoke: steering OK "
            f"({SMOKE_TICKS} ticks, length {self._match.snakes[0].length})"
        )

        # Phase 2 — wall death: steer up until the Head reaches the top Wall;
        # the frozen Match must then stop advancing.
        self._match.steer(0, Direction.UP)
        for _ in range(ARENA_ROWS + 2):
            if self._match.status is not MatchStatus.RUNNING:
                break
            self._match.tick()
            renderer.draw(self._match)
            pygame.display.flip()
            clock.tick(FRAMES_PER_SECOND)
        assert self._match.status is MatchStatus.GAME_OVER
        frozen_head = self._match.snakes[0].head
        self._match.tick()
        assert self._match.snakes[0].head == frozen_head
        print(
            f"snake2p smoke: wall death OK "
            f"(GAME_OVER at tick {self._match.tick_count})"
        )

        # Phase 3 — restart: the same path a keypress takes on game over;
        # the fresh Match runs a bounded number of ticks.
        self._restart()
        assert self._match.status is MatchStatus.RUNNING
        assert self._match.tick_count == 0
        assert self._match.snakes[0].length == START_LENGTH
        for _ in range(SMOKE_TICKS):
            self._match.tick()
            renderer.draw(self._match)
            pygame.display.flip()
            clock.tick(FRAMES_PER_SECOND)
        print(f"snake2p smoke: restart OK (fresh Match ran {SMOKE_TICKS} ticks)")

    def _restart(self) -> None:
        """Start a fresh Match — what a keypress on the game-over state does."""
        self._match = Match.new()
        self._game_over_age = 0