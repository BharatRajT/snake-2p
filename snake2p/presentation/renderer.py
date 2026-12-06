"""Rendering: draws the current Match state onto the window surface."""

import pygame

from snake2p.config import CELL_SIZE, WINDOW_HEIGHT
from snake2p.logic.arena import Cell
from snake2p.logic.match import Match, MatchStatus
from snake2p.logic.snake import Snake

WINDOW_BACKGROUND = (11, 13, 18)
ARENA_BACKGROUND = (22, 26, 34)
GRID_LINE = (33, 39, 50)
SNAKE_BODY_COLOR = (102, 221, 82)  # lime green — Player 1 (spec: Presentation)
SNAKE_HEAD_COLOR = (158, 246, 128)
FRUIT_COLOR = (235, 82, 82)
HUD_TEXT_COLOR = (188, 196, 210)
OVERLAY_DIM_COLOR = (8, 10, 14, 150)
OVERLAY_TEXT_COLOR = (236, 240, 248)


class Renderer:
    """Flat, code-drawn rendering of the Match (spec: Presentation).

    Ticket-02 scope: Snakes as flat squares with a brighter Head, the Fruit
    as a flat circle, the HUD strip showing the Snake's length, and a
    game-over overlay. Shapes, colors and particles are refined by
    ticket 08; Grass Patches and Power-ups arrive with tickets 03/05.
    """

    def __init__(self, surface: pygame.Surface) -> None:
        self._surface = surface
        self._hud_font = pygame.font.Font(None, 30)
        self._overlay_font = pygame.font.Font(None, 46)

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

        self._draw_fruit(match, origin_x, origin_y)
        for snake in match.snakes:
            self._draw_snake(snake, origin_x, origin_y)
        self._draw_hud(match, origin_x, arena_height)
        if match.status is MatchStatus.GAME_OVER:
            self._draw_game_over(arena)

    def _draw_snake(self, snake: Snake, origin_x: int, origin_y: int) -> None:
        for segment in snake.segments[1:]:
            pygame.draw.rect(
                self._surface,
                SNAKE_BODY_COLOR,
                self._cell_rect(segment, origin_x, origin_y),
            )
        pygame.draw.rect(
            self._surface,
            SNAKE_HEAD_COLOR,
            self._cell_rect(snake.head, origin_x, origin_y),
        )

    def _draw_fruit(self, match: Match, origin_x: int, origin_y: int) -> None:
        column, row = match.fruit.cell
        center = (
            origin_x + column * CELL_SIZE + CELL_SIZE // 2,
            origin_y + row * CELL_SIZE + CELL_SIZE // 2,
        )
        pygame.draw.circle(self._surface, FRUIT_COLOR, center, CELL_SIZE // 2 - 1)

    def _draw_hud(self, match: Match, origin_x: int, arena_height: int) -> None:
        text = self._hud_font.render(
            f"Length: {match.snakes[0].length}", True, HUD_TEXT_COLOR
        )
        hud_height = WINDOW_HEIGHT - arena_height
        self._surface.blit(
            text, (origin_x + 8, arena_height + (hud_height - text.get_height()) // 2)
        )

    def _draw_game_over(self, arena: pygame.Rect) -> None:
        dim = pygame.Surface((arena.width, arena.height), pygame.SRCALPHA)
        dim.fill(OVERLAY_DIM_COLOR)
        self._surface.blit(dim, arena.topleft)

        title = self._overlay_font.render("GAME OVER", True, OVERLAY_TEXT_COLOR)
        hint = self._hud_font.render(
            "Press any key to play again", True, OVERLAY_TEXT_COLOR
        )
        self._surface.blit(
            title,
            (arena.centerx - title.get_width() // 2, arena.centery - title.get_height() - 8),
        )
        self._surface.blit(
            hint,
            (arena.centerx - hint.get_width() // 2, arena.centery + 8),
        )

    @staticmethod
    def _cell_rect(cell: Cell, origin_x: int, origin_y: int) -> pygame.Rect:
        column, row = cell
        return pygame.Rect(
            origin_x + column * CELL_SIZE + 1,
            origin_y + row * CELL_SIZE + 1,
            CELL_SIZE - 2,
            CELL_SIZE - 2,
        )