"""Rendering: draws the current screen onto the window surface.

Every screen of the flow (spec: Screens & flow) is rendered here, flat and
code-drawn on a dark background: the Menu, the name-entry screen, the Match
(with its result overlay), and the pause overlay. Player Names live in the
presentation layer (App) and are passed in for the result overlay; the HUD
keeps its P1/P2 labels until ticket 08 adds names there. The Power-up star
and the Aura glow (ticket 06) are drawn here too. Shapes, colors, particles
and the disintegration are refined by ticket 08.
"""

import math
from collections.abc import Sequence

import pygame

from snake2p.config import CELL_SIZE, WINDOW_HEIGHT, WINDOW_WIDTH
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
# Power-up: a pulsing white-gold star, distinct from every Fruit color and
# both Snake colors (spec: Presentation); the Aura is a pulsing halo in the
# owning Snake's own color.
POWERUP_STAR_COLOR = (255, 214, 102)
AURA_GLOW_ALPHA = 96
HUD_TEXT_COLOR = (188, 196, 210)
OVERLAY_DIM_COLOR = (8, 10, 14, 150)
OVERLAY_TEXT_COLOR = (236, 240, 248)
# Unselected Menu/pause options recede; the selected one stays bright.
DIM_TEXT_COLOR = (112, 120, 136)

#: The Menu's two options (spec: Screens & flow).
MENU_OPTIONS: tuple[str, str] = ("Start", "Quit")
#: The pause overlay's two options (spec: Pause).
PAUSE_OPTIONS: tuple[str, str] = ("Resume", "Quit to menu")

#: Period of the star/aura pulse in milliseconds. Wall-clock driven so the
#: glow breathes smoothly at any tick rate.
PULSE_PERIOD_MS = 900


class Renderer:
    """Flat, code-drawn rendering of the Match (spec: Presentation).

    Draws the two dueling Snakes (Player 1 lime green, Player 2 cyan) as flat
    squares with brighter Heads, Grass Patches as translucent green overlays
    on the Arena floor (under the Fruit and Snakes), the Fruit as a flat
    circle, the Power-up as a pulsing white-gold star, Auras as pulsing
    own-color halos under their Snakes, the HUD strip showing both lengths,
    a result overlay for a finished Match (the winning Player Name — or TIE!
    — with final lengths), and the Menu, name-entry and pause screens.
    Shapes, colors, particles and the disintegration are refined by ticket
    08.
    """

    def __init__(self, surface: pygame.Surface) -> None:
        self._surface = surface
        self._title_font = pygame.font.Font(None, 64)
        self._hud_font = pygame.font.Font(None, 30)
        self._overlay_font = pygame.font.Font(None, 46)
        self._grass_layer: pygame.Surface | None = None
        self._aura_layer: pygame.Surface | None = None
        self._field_font = pygame.font.Font(None, 36)

    # -- Match ---------------------------------------------------------------

    def draw(self, match: Match, player_names: Sequence[str]) -> None:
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
        self._draw_auras(match, origin_x, origin_y, arena_width, arena_height)
        self._draw_fruit(match, origin_x, origin_y)
        self._draw_powerup(match, origin_x, origin_y)
        for index, snake in enumerate(match.snakes):
            self._draw_snake(snake, index, origin_x, origin_y)
        self._draw_hud(match, origin_x, arena_height)
        if match.status is not MatchStatus.RUNNING:
            self._draw_result(match, arena, player_names)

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

    def _draw_auras(
        self,
        match: Match,
        origin_x: int,
        origin_y: int,
        arena_width: int,
        arena_height: int,
    ) -> None:
        """Pulsing own-color halos around every snake holding an Aura.

        Drawn on a cached SRCALPHA layer under the Snakes (and the Fruit);
        the wall-clock pulse keeps the glow breathing at any tick rate.
        Ticket 08 polishes the effect.
        """
        if not any(match.aura_ticks):
            return
        if (
            self._aura_layer is None
            or self._aura_layer.get_size() != (arena_width, arena_height)
        ):
            self._aura_layer = pygame.Surface(
                (arena_width, arena_height), pygame.SRCALPHA
            )
        self._aura_layer.fill((0, 0, 0, 0))
        phase = (pygame.time.get_ticks() % PULSE_PERIOD_MS) / PULSE_PERIOD_MS
        alpha = int(AURA_GLOW_ALPHA * (0.65 + 0.35 * math.sin(math.tau * phase)))
        for index, snake in enumerate(match.snakes):
            if match.aura_ticks[index] <= 0:
                continue
            color = SNAKE_COLORS[index]["head"]
            for segment in snake.segments:
                column, row = segment
                pygame.draw.circle(
                    self._aura_layer,
                    (*color, alpha),
                    (
                        column * CELL_SIZE + CELL_SIZE // 2,
                        row * CELL_SIZE + CELL_SIZE // 2,
                    ),
                    CELL_SIZE // 2 + 2,
                )
        self._surface.blit(self._aura_layer, (origin_x, origin_y))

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

    def _draw_powerup(self, match: Match, origin_x: int, origin_y: int) -> None:
        """The Power-up: a pulsing white-gold five-point star (ticket 06).

        Distinct from every Fruit color and both Snake colors; ticket 08
        polishes the shape and glow.
        """
        if match.powerup is None:
            return
        column, row = match.powerup
        center = (
            origin_x + column * CELL_SIZE + CELL_SIZE // 2,
            origin_y + row * CELL_SIZE + CELL_SIZE // 2,
        )
        phase = (pygame.time.get_ticks() % PULSE_PERIOD_MS) / PULSE_PERIOD_MS
        scale = 0.85 + 0.2 * math.sin(math.tau * phase)
        outer = (CELL_SIZE / 2 + 2) * scale
        pygame.draw.polygon(
            self._surface,
            POWERUP_STAR_COLOR,
            _star_points(center, outer, outer * 0.45),
        )

    def _draw_hud(self, match: Match, origin_x: int, arena_height: int) -> None:
        text = self._hud_font.render(self._lengths_text(match), True, HUD_TEXT_COLOR)
        hud_height = WINDOW_HEIGHT - arena_height
        self._surface.blit(
            text, (origin_x + 8, arena_height + (hud_height - text.get_height()) // 2)
        )

    def _draw_result(
        self, match: Match, arena: pygame.Rect, player_names: Sequence[str]
    ) -> None:
        dim = pygame.Surface((arena.width, arena.height), pygame.SRCALPHA)
        dim.fill(OVERLAY_DIM_COLOR)
        self._surface.blit(dim, arena.topleft)

        title = self._overlay_font.render(
            _result_title(match.status, player_names), True, OVERLAY_TEXT_COLOR
        )
        lengths = self._hud_font.render(
            _named_lengths_text(match, player_names), True, OVERLAY_TEXT_COLOR
        )
        hint = self._hud_font.render(
            "Press any key to return to the menu", True, OVERLAY_TEXT_COLOR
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

    # -- Menu ------------------------------------------------------------------

    def draw_menu(self, selected: int) -> None:
        """The Menu: title, Start / Quit options, keyboard hint."""
        surface = self._surface
        surface.fill(WINDOW_BACKGROUND)
        title = self._title_font.render("SNAKE 2P", True, OVERLAY_TEXT_COLOR)
        surface.blit(title, (WINDOW_WIDTH // 2 - title.get_width() // 2, 170))
        self._draw_options(MENU_OPTIONS, selected, top_y=330)
        hint = self._hud_font.render(
            "Up/Down: move    Enter: select", True, HUD_TEXT_COLOR
        )
        surface.blit(hint, (WINDOW_WIDTH // 2 - hint.get_width() // 2, 560))

    # -- Name entry --------------------------------------------------------------

    def draw_name_entry(self, names: Sequence[str], active_field: int) -> None:
        """The name-entry screen: two editable Player Name fields.

        The active field is outlined in its Player's Snake color with a caret
        behind the text; each field is labelled with its seat.
        """
        surface = self._surface
        surface.fill(WINDOW_BACKGROUND)
        title = self._overlay_font.render("PLAYER NAMES", True, OVERLAY_TEXT_COLOR)
        surface.blit(title, (WINDOW_WIDTH // 2 - title.get_width() // 2, 130))
        for index, name in enumerate(names):
            color = SNAKE_COLORS[index]["body"]
            label = self._hud_font.render(f"Player {index + 1}", True, color)
            box = pygame.Rect(0, 0, 480, 58)
            box.centerx = WINDOW_WIDTH // 2
            box.centery = 300 + index * 120
            surface.blit(label, (box.left, box.top - label.get_height() - 8))
            pygame.draw.rect(surface, ARENA_BACKGROUND, box)
            active = index == active_field
            pygame.draw.rect(
                surface, color if active else GRID_LINE, box, width=3 if active else 2
            )
            text = self._field_font.render(name, True, OVERLAY_TEXT_COLOR)
            surface.blit(
                text, (box.left + 18, box.centery - text.get_height() // 2)
            )
            if active:
                caret = self._field_font.render("|", True, color)
                surface.blit(
                    caret,
                    (
                        box.left + 18 + text.get_width() + 3,
                        box.centery - caret.get_height() // 2,
                    ),
                )
        for line, y in (
            ("Type to edit    Backspace to delete    Esc to go back", 520),
            ("Tab or Up/Down to switch field    Enter to start the Match", 560),
        ):
            hint = self._hud_font.render(line, True, HUD_TEXT_COLOR)
            surface.blit(hint, (WINDOW_WIDTH // 2 - hint.get_width() // 2, y))

    # -- Pause ---------------------------------------------------------------------

    def draw_pause(self, selected: int) -> None:
        """The pause overlay: dims the window, offers Resume / Quit to menu."""
        dim = pygame.Surface(self._surface.get_size(), pygame.SRCALPHA)
        dim.fill(OVERLAY_DIM_COLOR)
        self._surface.blit(dim, (0, 0))
        title = self._overlay_font.render("PAUSED", True, OVERLAY_TEXT_COLOR)
        self._surface.blit(
            title, (WINDOW_WIDTH // 2 - title.get_width() // 2, 220)
        )
        self._draw_options(PAUSE_OPTIONS, selected, top_y=330)
        hint = self._hud_font.render(
            "Up/Down: move    Enter: select    Esc: resume", True, HUD_TEXT_COLOR
        )
        self._surface.blit(hint, (WINDOW_WIDTH // 2 - hint.get_width() // 2, 560))

    # -- Shared --------------------------------------------------------------------

    def _draw_options(
        self, options: Sequence[str], selected: int, top_y: int
    ) -> None:
        """A vertical option list; the selected option is bright with a caret."""
        for index, option in enumerate(options):
            y = top_y + index * 70
            color = OVERLAY_TEXT_COLOR if index == selected else DIM_TEXT_COLOR
            rendered = self._overlay_font.render(option, True, color)
            x = WINDOW_WIDTH // 2 - rendered.get_width() // 2
            self._surface.blit(rendered, (x, y))
            if index == selected:
                caret = self._overlay_font.render(">", True, SNAKE_COLORS[0]["head"])
                self._surface.blit(caret, (x - caret.get_width() - 14, y))


def _result_title(status: MatchStatus, player_names: Sequence[str]) -> str:
    """The result overlay's title: the winning Player Name, or TIE!."""
    if status is MatchStatus.PLAYER_1_WINS:
        return f"{player_names[0]} WINS!"
    if status is MatchStatus.PLAYER_2_WINS:
        return f"{player_names[1]} WINS!"
    return "TIE!"


def _named_lengths_text(match: Match, player_names: Sequence[str]) -> str:
    """Final lengths on the result overlay, labelled by Player Name."""
    return "    ".join(
        f"{player_names[index]} length: {snake.length}"
        for index, snake in enumerate(match.snakes)
    )


def _star_points(
    center: tuple[int, int], outer: float, inner: float, spikes: int = 5
) -> list[tuple[int, int]]:
    """The vertices of an n-pointed star, first point up."""
    points: list[tuple[int, int]] = []
    for i in range(spikes * 2):
        radius = outer if i % 2 == 0 else inner
        angle = math.pi / spikes * i - math.pi / 2
        points.append(
            (
                int(center[0] + radius * math.cos(angle)),
                int(center[1] + radius * math.sin(angle)),
            )
        )
    return points