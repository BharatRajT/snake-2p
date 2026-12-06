"""Rendering: draws the current Match state onto the window surface."""

import pygame

from snake2p.config import CELL_SIZE
from snake2p.logic.match import Match

WINDOW_BACKGROUND = (11, 13, 18)
ARENA_BACKGROUND = (22, 26, 34)
GRID_LINE = (33, 39, 50)


class Renderer:
    """Flat, code-drawn Arena backdrop (spec: Presentation).

    Skeleton scope: the dark Arena sized for the 91x52 grid with a subtle
    cell grid, plus the empty HUD strip below it. Snakes, Fruit, Grass
    Patches, Power-ups and particles render in later tickets.
    """

    def __init__(self, surface: pygame.Surface) -> None:
        self._surface = surface

    def draw(self, match: Match) -> None:
        surface = self._surface
        surface.fill(WINDOW_BACKGROUND)

        columns = match.arena.columns
        rows = match.arena.rows
        arena_width = columns * CELL_SIZE
        arena_height = rows * CELL_SIZE
        origin_x = (surface.get_width() - arena_width) // 2
        origin_y = 0

        arena = pygame.Rect(origin_x, origin_y, arena_width, arena_height)
        pygame.draw.rect(surface, ARENA_BACKGROUND, arena)
        for column in range(1, columns):
            x = origin_x + column * CELL_SIZE
            pygame.draw.line(
                surface, GRID_LINE, (x, origin_y), (x, origin_y + arena_height)
            )
        for row in range(1, rows):
            y = origin_y + row * CELL_SIZE
            pygame.draw.line(
                surface, GRID_LINE, (origin_x, y), (origin_x + arena_width, y)
            )