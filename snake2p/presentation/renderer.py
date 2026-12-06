"""Rendering: draws the current Match state onto the window surface."""

import pygame

from snake2p.config import CELL_SIZE, WINDOW_HEIGHT
from snake2p.logic.arena import Cell
from snake2p.logic.match import Match, MatchStatus
from snake2p.logic.snake import Snake

WINDOW_BACKGROUND = (11, 13, 18)
ARENA_BACKGROUND = (22, 26, 34)
GRID_LINE = (33, 39, 50)
# Player 1 is lime green, Player 2 is cyan (spec: Presentation). Per-player
# keys let the two Snakes be told apart at a glance.
SNAKE_COLORS: dict[int, dict[str, tuple[int, int, int]]] = {
    0: {"body": (102, 221, 82), "head": (158, 246, 128)},  # lime green
    1: {"body": (64, 196, 224), "head": (140, 230, 245)},  # cyan
}
FRUIT_COLOR = (235, 82, 82)
# Grass Patches: translucent green over the Arena floor (spec: Presentation).
GRASS_COLOR = (86, 168, 74, 70)
HUD_TEXT_COLOR = (188, 196, 210)
OVERLAY_DIM_COLOR = (8, 10, 14, 150)
OVERLAY_TEXT_COLOR = (236, 240, 248)

_RESULT_TITLES: dict[MatchStatus, str] = {
    MatchStatus.PLAYER_1_WINS: "PLAYER 1 WINS!",
    MatchStatus.PLAYER_2_WINS: "PLAYER 2 WINS!",
    MatchStatus.TIE: "TIE!",
}


class Renderer:
    """Flat, code-drawn rendering of the Match (spec: Presentation).

    Ticket-05 scope: the two dueling Snakes (Player 1 lime green, Player 2
    cyan) as flat squares with brighter Heads, Grass Patches as translucent
    green overlays on the Arena floor (under the Fruit and Snakes), the Fruit
    as a flat circle, the HUD strip showing both lengths, and a result
    overlay for a finished Match (winner or TIE, with final lengths). Shapes,
    colors, particles and the disintegration are refined by ticket 08; the
    Power-up arrives with ticket 06.
    """

    def __init__(self, surface: pygame.Surface) -> None:
        self._surface = surface
        self._hud_font = pygame.font.Font(None, 30)
        self._overlay_font = pygame.font.Font(None, 46)
        self._grass_layer: pygame.Surface | None = None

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

        self._draw_grass(match, origin_x, origin_y, arena_width, arena_height)
        self._draw_fruit(match, origin_x, origin_y)
        for index, snake in enumerate(match.snakes):
            self._draw_snake(snake, index, origin_x, origin_y)
        self._draw_hud(match, origin_x, arena_height)
        if match.status is not MatchStatus.RUNNING:
            self._draw_result(match, arena)

    def _draw_grass(
        self,
        match: Match,
        origin_x: int,
        origin_y: int,
        arena_width: int,
        arena_height: int,
    ) -> None:
        """Translucent Grass Patches on the Arena floor, under Fruit and Snakes.

        The patches are rebuilt on a cached SRCALPHA layer every frame — the
        cell count is small (well under 200), so this stays cheap at 60fps.
        """
        if (
            self._grass_layer is None
            or self._grass_layer.get_size() != (arena_width, arena_height)
        ):
            self._grass_layer = pygame.Surface(
                (arena_width, arena_height), pygame.SRCALPHA
            )
        self._grass_layer.fill((0, 0, 0, 0))
        for column, row in match.grass:
            pygame.draw.rect(
                self._grass_layer,
                GRASS_COLOR,
                pygame.Rect(
                    column * CELL_SIZE + 1,
                    row * CELL_SIZE + 1,
                    CELL_SIZE - 2,
                    CELL_SIZE - 2,
                ),
            )
        self._surface.blit(self._grass_layer, (origin_x, origin_y))

    def _draw_snake(self, snake: Snake, index: int, origin_x: int, origin_y: int) -> None:
        colors = SNAKE_COLORS[index]
        for segment in snake.segments[1:]:
            pygame.draw.rect(
                self._surface,
                colors["body"],
                self._cell_rect(segment, origin_x, origin_y),
            )
        pygame.draw.rect(
            self._surface,
            colors["head"],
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
        text = self._hud_font.render(self._lengths_text(match), True, HUD_TEXT_COLOR)
        hud_height = WINDOW_HEIGHT - arena_height
        self._surface.blit(
            text, (origin_x + 8, arena_height + (hud_height - text.get_height()) // 2)
        )

    def _draw_result(self, match: Match, arena: pygame.Rect) -> None:
        dim = pygame.Surface((arena.width, arena.height), pygame.SRCALPHA)
        dim.fill(OVERLAY_DIM_COLOR)
        self._surface.blit(dim, arena.topleft)

        title = self._overlay_font.render(
            _RESULT_TITLES[match.status], True, OVERLAY_TEXT_COLOR
        )
        lengths = self._hud_font.render(
            self._lengths_text(match), True, OVERLAY_TEXT_COLOR
        )
        hint = self._hud_font.render(
            "Press any key to play again", True, OVERLAY_TEXT_COLOR
        )
        self._surface.blit(
            title,
            (arena.centerx - title.get_width() // 2, arena.centery - title.get_height() - 24),
        )
        self._surface.blit(
            lengths, (arena.centerx - lengths.get_width() // 2, arena.centery + 4)
        )
        self._surface.blit(
            hint,
            (arena.centerx - hint.get_width() // 2, arena.centery + 36),
        )

    @staticmethod
    def _lengths_text(match: Match) -> str:
        return "    ".join(
            f"P{index + 1} length: {snake.length}"
            for index, snake in enumerate(match.snakes)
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