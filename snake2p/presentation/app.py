"""The App: owns the pygame window and the loop that drives the logic layer."""

import pygame

from snake2p.config import (
    FRAMES_PER_SECOND,
    TICKS_PER_SECOND,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from snake2p.logic.match import Match
from snake2p.presentation.renderer import Renderer

# Bounded number of Match ticks for the headless smoke run (--smoke).
SMOKE_TICKS = 16


class App:
    """Runs one launch of Snake 2P: window, event loop, tick pump.

    The logic layer (Match) advances at TICKS_PER_SECOND; rendering reads its
    state every frame. Esc (and closing the window) quits cleanly.
    """

    def __init__(self, smoke: bool = False) -> None:
        self._smoke = smoke
        self._match = Match()

    def run(self) -> int:
        pygame.init()
        # Fixed-size window: RESIZABLE is deliberately not set (spec: Window).
        screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Snake 2P")
        clock = pygame.time.Clock()
        renderer = Renderer(screen)

        tick_interval = 1.0 / TICKS_PER_SECOND
        tick_accumulator = 0.0
        running = True
        try:
            while running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        # Skeleton scope: Esc quits cleanly; the pause overlay
                        # (spec: Pause) arrives with the Match-flow ticket.
                        running = False

                frame_seconds = clock.tick(FRAMES_PER_SECOND) / 1000.0
                if self._smoke:
                    self._match.tick()
                    if self._match.tick_count >= SMOKE_TICKS:
                        running = False
                else:
                    tick_accumulator += frame_seconds
                    while tick_accumulator >= tick_interval:
                        self._match.tick()
                        tick_accumulator -= tick_interval

                renderer.draw(self._match)
                pygame.display.flip()
        finally:
            pygame.quit()

        if self._smoke:
            print(
                f"Snake 2P headless smoke run OK: "
                f"{self._match.tick_count} ticks rendered at "
                f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}"
            )
        return 0