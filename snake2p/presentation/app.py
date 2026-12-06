"""The App: owns the pygame window, the screen flow, and the loop.

Screen flow (spec: Screens & flow; ticket 04), keyboard-only throughout:

    Menu -> name entry -> Match <-> Paused -> Result -> Menu

Key handling is factored out of the event loop into ``App._handle_key`` so
the headless smoke run can drive the very same screens without real key
events; the method returns True when the app should quit. Player Names live
in this presentation-layer file and are passed to the Renderer for the
result overlay — the logic layer stays pygame-free and name-agnostic.
Nothing is persisted: every launch begins at the Menu with fresh defaults.
"""

import io
import random
import wave
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path

import pygame

from snake2p.audio import synth
from snake2p.config import (
    ARENA_ROWS,
    CELL_SIZE,
    FRAMES_PER_SECOND,
    POWERUP_EFFECT_TICKS,
    POWERUP_LIFETIME_TICKS,
    TICKS_PER_SECOND,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from snake2p.logic.arena import Arena, Cell
from snake2p.logic.fruit import FRUIT_TYPES, Fruit
from snake2p.logic.match import Match, MatchStatus
from snake2p.logic.snake import START_LENGTH, Direction, Snake
from snake2p.presentation.particles import ParticleSystem
from snake2p.presentation.renderer import (
    FRUIT_COLORS,
    SNAKE_COLORS,
    Renderer,
    _named_lengths_text,
    _result_title,
)
from snake2p.presentation.sfx import SfxPlayer

# Bounded number of Match ticks for the headless smoke run (--smoke).
SMOKE_TICKS = 16
# Fixed seed so the smoke run's Fruit placement is deterministic.
SMOKE_SEED = 20261206
# Fixed seed for the grass-generation smoke phase (distinct from SMOKE_SEED
# so the checked layout is not the same one the steering phases play on).
SMOKE_GRASS_SEED = 777001
# Steering cycles for the smoke run: consecutive headings are never opposites,
# so every steer lands, and each cycle keeps its Snake looping in a small
# safe area near its start, clear of the Walls.
SMOKE_STEER_CYCLE_P1 = (Direction.DOWN, Direction.RIGHT, Direction.UP, Direction.LEFT)
SMOKE_STEER_CYCLE_P2 = (Direction.UP, Direction.LEFT, Direction.DOWN, Direction.RIGHT)

# Player Name defaults and the length cap (spec: Screens & flow). Names are
# presentation-only and never written to disk: every launch begins at the
# Menu with fresh defaults.
DEFAULT_PLAYER_NAMES: tuple[str, str] = ("Player 1", "Player 2")
MAX_NAME_LENGTH = 12

# Frames of a finished Match before a keypress returns to the Menu. Without
# this grace, a held steering key (SDL auto-repeat) would leave the result
# screen the instant the Match ends, before the player can see the outcome.
RESULT_GRACE_FRAMES = 30

# Frames of the disintegration beat between Match end and the result screen
# (spec: ~1 second at 60fps; ticket 08), the stagger between per-segment
# bursts, and the burst size per segment.
DISINTEGRATION_FRAMES = FRAMES_PER_SECOND
DISSOLVE_STAGGER_FRAMES = 2
DISSOLVE_BURST_COUNT = 8

# Seconds between Match ticks at the tick rate.
TICK_INTERVAL = 1.0 / TICKS_PER_SECOND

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

# Main Enter and numpad Enter both confirm a choice.
CONFIRM_KEYS = frozenset((pygame.K_RETURN, pygame.K_KP_ENTER))
# Up/Down move a selection; on name entry they also switch fields.
NAVIGATION_KEYS = frozenset((pygame.K_UP, pygame.K_DOWN))


def _char_from_key(key: int) -> str:
    """The character a key code types, or "" when it types nothing.

    The live loop passes each KEYDOWN event's translated character; the
    smoke run drives typing through bare key codes, so letters and digits
    fall back to their pygame key name (Space is special-cased because its
    key name is the word "space").
    """
    if key == pygame.K_SPACE:
        return " "
    name = pygame.key.name(key)
    return name if len(name) == 1 and name.isprintable() else ""


class Screen(Enum):
    """The screens of one launch (spec: Screens & flow)."""

    MENU = auto()
    """Start / Quit; every launch begins here."""

    NAME_ENTRY = auto()
    """Two editable Player Name fields; confirming starts the Match."""

    MATCH = auto()
    """A live duel; Esc pauses."""

    PAUSED = auto()
    """A frozen Match behind the pause overlay (Resume / Quit to menu)."""

    DISINTEGRATING = auto()
    """The losing Snake(s) dissolve into particles for ~1 second before the
    result screen (ticket 08). Input is ignored during the beat."""

    RESULT = auto()
    """A finished Match; any key returns to the Menu."""


def _patch_components(grass: frozenset[Cell]) -> list[set[Cell]]:
    """Smoke-only helper: split grass cells into 4-connected components.

    Each component is one Grass Patch; generation keeps seeds far enough
    apart that blobs never touch, so components map 1:1 to patches.
    """
    remaining = set(grass)
    components: list[set[Cell]] = []
    while remaining:
        start = remaining.pop()
        component = {start}
        stack = [start]
        while stack:
            column, row = stack.pop()
            for neighbour in (
                (column + 1, row),
                (column - 1, row),
                (column, row + 1),
                (column, row - 1),
            ):
                if neighbour in remaining:
                    remaining.remove(neighbour)
                    component.add(neighbour)
                    stack.append(neighbour)
        components.append(component)
    return components


class _SmokeForcedRng(random.Random):
    """A Random whose random() always returns 0.0, so the Power-up spawn
    roll always succeeds. Every other rng path the game uses (choice,
    randint, randrange, shuffle) draws from getrandbits and never calls
    random(), so only the spawn roll is forced."""

    def random(self) -> float:
        return 0.0


class _RecordingSfx:
    """Smoke-only SfxPlayer stand-in that records play() calls.

    Mirrors the SfxPlayer surface App uses (init/play/enabled) so the
    trigger wiring can be verified without a mixer.
    """

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.enabled = True

    def init(self) -> bool:
        return True

    def play(self, name: str) -> None:
        self.calls.append(name)


@dataclass(frozen=True)
class _MatchEventState:
    """The diffable event surface of a Match (tickets 07/08).

    Named fields replace the old positional tuple: the per-frame event diff
    reads intent, not indices.
    """

    fruit_cell: Cell
    fruit_kind: str
    powerup: Cell | None
    powerup_ticks: int
    status: MatchStatus
    aura_ticks: tuple[int, int]


class App:
    """Runs one launch of Snake 2P: window, screen flow, tick pump.

    The logic layer (Match) advances at TICKS_PER_SECOND while the Match
    screen is live; every other screen freezes it — paused, finished, or not
    yet started. W/A/S/D steer Player 1's Snake and the arrow keys steer
    Player 2's; Esc pauses during a Match. All key handling goes through
    ``_handle_key``, which returns True when the app should quit; the live
    loop and the headless smoke run drive the same screens through it.
    """

    def __init__(
        self,
        smoke: bool = False,
        rng: random.Random | None = None,
        sfx: SfxPlayer | _RecordingSfx | None = None,
    ) -> None:
        self._smoke = smoke
        # Optional deterministic source for Matches started through the
        # screen flow; the smoke run seeds it, live launches use fresh
        # randomness.
        self._rng = rng
        # Sound: real synthesized SFX by default; the smoke run injects a
        # recorder to verify trigger wiring without a mixer.
        self._sfx = sfx if sfx is not None else SfxPlayer()
        # Diff baseline for match-event detection (tickets 07/08).
        self._audio_state: _MatchEventState | None = None
        # Particles + the staggered disintegration queue (ticket 08).
        self._particles = ParticleSystem()
        self._disintegration_age = 0
        self._dissolve_queue: list[
            tuple[int, tuple[int, int], tuple[int, int, int]]
        ] = []
        self._screen = Screen.MENU
        self._menu_selection = 0
        self._player_names = list(DEFAULT_PLAYER_NAMES)
        self._name_field = 0
        self._match: Match | None = None
        self._pause_selection = 0
        self._match_over_age = 0
        self._tick_accumulator = 0.0

    def run(self) -> int:
        pygame.init()
        # Synthesized SFX; degrades to silence when no audio device exists
        # (headless launches use the dummy driver, which does work).
        self._sfx.init()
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

    # -- Live loop ----------------------------------------------------------------

    def _run_live(self, renderer: Renderer, clock: pygame.time.Clock) -> None:
        """The real-time loop: events, screen updates, the 8Hz tick pump."""
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if self._handle_key(event.key, event.unicode):
                        running = False

            frame_seconds = clock.tick(FRAMES_PER_SECOND) / 1000.0
            self._pump_ticks(frame_seconds)
            self._update()
            self._render(renderer)
            pygame.display.flip()

    def _pump_ticks(self, frame_seconds: float) -> None:
        """Advance the Match by the elapsed time — Match screen only.

        Paused, finished, Menu and name entry pump no ticks: everything
        freezes (spec: Pause).
        """
        if self._screen is not Screen.MATCH or self._match is None:
            return
        self._tick_accumulator += frame_seconds
        while (
            self._tick_accumulator >= TICK_INTERVAL
            and self._match.status is MatchStatus.RUNNING
        ):
            self._match.tick()
            self._tick_accumulator -= TICK_INTERVAL

    def _update(self) -> None:
        """Per-frame screen transitions, audio diffing, particles, and grace."""
        self._play_match_audio()
        if self._screen in (Screen.MATCH, Screen.DISINTEGRATING):
            self._particles.update(1.0 / FRAMES_PER_SECOND)
        if self._screen is Screen.MATCH:
            if (
                self._match is not None
                and self._match.status is not MatchStatus.RUNNING
            ):
                # The duel is over: the losing Snake(s) disintegrate for a
                # beat before the result screen (ticket 08).
                self._disintegration_age = 0
                self._begin_disintegration()
                self._screen = Screen.DISINTEGRATING
        elif self._screen is Screen.DISINTEGRATING:
            self._disintegration_age += 1
            self._release_due_bursts()
            if self._disintegration_age >= DISINTEGRATION_FRAMES:
                self._screen = Screen.RESULT
                self._match_over_age = 0
        elif self._screen is Screen.RESULT:
            self._match_over_age += 1

    def _render(self, renderer: Renderer) -> None:
        """Draw the current screen."""
        if self._screen is Screen.MENU:
            renderer.draw_menu(self._menu_selection)
        elif self._screen is Screen.NAME_ENTRY:
            renderer.draw_name_entry(self._player_names, self._name_field)
        else:
            assert self._match is not None
            renderer.draw(
                self._match,
                self._player_names,
                particles=self._particles,
                hide_result=self._screen is Screen.DISINTEGRATING,
            )
            if self._screen is Screen.PAUSED:
                renderer.draw_pause(self._pause_selection)

    # -- Match audio -------------------------------------------------------------------

    def _audio_snapshot(self) -> _MatchEventState | None:
        """The diffable event surface of the current Match (tickets 07/08)."""
        if self._match is None:
            return None
        return _MatchEventState(
            fruit_cell=self._match.fruit.cell,
            fruit_kind=self._match.fruit.kind,
            powerup=self._match.powerup,
            powerup_ticks=self._match.powerup_ticks,
            status=self._match.status,
            aura_ticks=self._match.aura_ticks,
        )

    def _play_match_audio(self) -> None:
        """React to Match events detected by state diffing (tickets 07/08).

        A dedicated per-frame method (called from _update) so event
        detection survives screen-flow restructuring: the Fruit's cell
        changed → eat sound + a particle burst in the Fruit's color at the
        eaten cell; the Power-up cleared while an Aura armed → sparkle (a
        silent vanish fires nothing); RUNNING → terminal → death plus the
        win jingle or the tie tone.
        """
        after = self._audio_snapshot()
        before = self._audio_state
        self._audio_state = after
        if before is None or after is None:
            return
        if before.fruit_cell != after.fruit_cell:
            self._sfx.play("eat")
            self._particles.burst(
                self._cell_center(before.fruit_cell),
                FRUIT_COLORS.get(before.fruit_kind, FRUIT_COLORS["apple"]),
                count=12,
            )
        if before.powerup is not None and after.powerup is None:
            # The Power-up was eaten (sparkle) unless it silently vanished:
            # a vanish only happens at exactly 1 lifetime tick left, so a
            # higher count — or an arming Aura — means eaten. (Residual
            # edge: eaten at exactly 1 tick left with a full Aura — too
            # rare to track through a state diff.)
            eaten = any(
                a > b for a, b in zip(after.aura_ticks, before.aura_ticks)
            ) or before.powerup_ticks > 1
            if eaten:
                self._sfx.play("sparkle")
        if (
            before.status is MatchStatus.RUNNING
            and after.status is not MatchStatus.RUNNING
        ):
            self._sfx.play("death")
            self._sfx.play("tie" if after.status is MatchStatus.TIE else "win")

    def _cell_center(self, cell: Cell) -> tuple[int, int]:
        """The window-pixel center of an Arena cell (particles are drawn in
        window coordinates)."""
        match = self._match
        assert match is not None
        arena_width = match.arena.columns * CELL_SIZE
        origin_x = (WINDOW_WIDTH - arena_width) // 2
        column, row = cell
        return (
            origin_x + column * CELL_SIZE + CELL_SIZE // 2,
            row * CELL_SIZE + CELL_SIZE // 2,
        )

    def _begin_disintegration(self) -> None:
        """Queue the losing Snake(s) for a staggered particle dissolve.

        The loser is the dead Snake; on a TIE both Snakes dissolve (spec:
        Presentation). Bursts are staggered along the body for a sweeping
        dissolve; the surviving Snake stays visible for the beat.
        """
        match = self._match
        assert match is not None
        if match.status is MatchStatus.TIE:
            dissolving = (0, 1)
        elif match.status is MatchStatus.PLAYER_1_WINS:
            dissolving = (1,)
        else:
            dissolving = (0,)
        self._dissolve_queue = []
        for index in dissolving:
            color = SNAKE_COLORS[index]["head"]
            for position, segment in enumerate(match.snakes[index].segments):
                delay = min(
                    position * DISSOLVE_STAGGER_FRAMES, DISINTEGRATION_FRAMES - 10
                )
                self._dissolve_queue.append(
                    (delay, self._cell_center(segment), color)
                )

    def _release_due_bursts(self) -> None:
        """Emit the disintegration bursts whose stagger delay has arrived."""
        still_queued = []
        for delay, center, color in self._dissolve_queue:
            if delay <= self._disintegration_age:
                self._particles.burst(
                    center, color, count=DISSOLVE_BURST_COUNT, speed=110.0, life=0.9
                )
            else:
                still_queued.append((delay, center, color))
        self._dissolve_queue = still_queued

    # -- Key handling ----------------------------------------------------------------

    def _handle_key(self, key: int, text: str = "") -> bool:
        """Handle one keypress on the current screen; True means quit.

        The event loop and the headless smoke run both drive the screens
        through this method, so the flow is identical with and without a
        window. ``text`` is the character the key typed; the smoke run
        leaves it empty and types through bare key codes instead.
        """
        if self._screen is Screen.MENU:
            return self._handle_menu_key(key)
        if self._screen is Screen.NAME_ENTRY:
            return self._handle_name_entry_key(key, text)
        if self._screen is Screen.MATCH:
            return self._handle_match_key(key)
        if self._screen is Screen.PAUSED:
            return self._handle_pause_key(key)
        if self._screen is Screen.DISINTEGRATING:
            return False  # The beat plays out; input is ignored.
        return self._handle_result_key(key)

    def _handle_menu_key(self, key: int) -> bool:
        if key in NAVIGATION_KEYS:
            self._menu_selection = 1 - self._menu_selection
            self._sfx.play("move")
        elif key in CONFIRM_KEYS:
            self._sfx.play("select")
            if self._menu_selection == 0:
                self._open_name_entry()
            else:
                return True  # Quit closes the app.
        elif key == pygame.K_ESCAPE:
            return True  # The Menu is the top level: Esc quits.
        return False

    def _handle_name_entry_key(self, key: int, text: str) -> bool:
        if key == pygame.K_ESCAPE:
            self._screen = Screen.MENU
        elif key == pygame.K_TAB or key in NAVIGATION_KEYS:
            self._name_field = 1 - self._name_field
        elif key in CONFIRM_KEYS:
            self._sfx.play("confirm")
            if self._name_field == 0:
                self._name_field = 1
            else:
                self._start_match()
        elif key == pygame.K_BACKSPACE:
            field = self._name_field
            self._player_names[field] = self._player_names[field][:-1]
        else:
            # The empty string is vacuously "printable", so check for
            # content first; otherwise fall back to the key code.
            typed = text if text and text.isprintable() else _char_from_key(key)
            if typed:
                field = self._name_field
                self._player_names[field] = (
                    self._player_names[field] + typed
                )[:MAX_NAME_LENGTH]
        return False

    def _handle_match_key(self, key: int) -> bool:
        if key == pygame.K_ESCAPE:
            self._pause_selection = 0
            self._screen = Screen.PAUSED
        elif key in KEY_TO_DIRECTION_P1:
            assert self._match is not None
            self._match.steer(0, KEY_TO_DIRECTION_P1[key])
        elif key in KEY_TO_DIRECTION_P2:
            assert self._match is not None
            self._match.steer(1, KEY_TO_DIRECTION_P2[key])
        return False

    def _handle_pause_key(self, key: int) -> bool:
        if key == pygame.K_ESCAPE:
            self._resume_match()
        elif key in NAVIGATION_KEYS:
            self._pause_selection = 1 - self._pause_selection
        elif key in CONFIRM_KEYS:
            if self._pause_selection == 0:
                self._resume_match()
            else:
                self._return_to_menu()  # Quit to menu abandons the Match.
        return False

    def _handle_result_key(self, key: int) -> bool:
        # Any key returns to the Menu — but only after the grace period,
        # so a held steering key can't skip past the result.
        if self._match_over_age >= RESULT_GRACE_FRAMES:
            self._return_to_menu()
        return False

    # -- Screen transitions ----------------------------------------------------------------

    def _open_name_entry(self) -> None:
        """Open name entry with fresh default Player Names (no persistence)."""
        self._player_names = list(DEFAULT_PLAYER_NAMES)
        self._name_field = 0
        self._screen = Screen.NAME_ENTRY

    def _start_match(self) -> None:
        """Start a fresh Match with the confirmed Player Names."""
        self._match = Match.new(rng=self._rng)
        self._match_over_age = 0
        self._tick_accumulator = 0.0
        self._audio_state = self._audio_snapshot()  # baseline: no phantom events
        self._particles.clear()
        self._dissolve_queue = []
        self._disintegration_age = 0
        self._screen = Screen.MATCH

    def _resume_match(self) -> None:
        """Leave the pause overlay; the frozen Match carries on."""
        self._tick_accumulator = 0.0
        self._screen = Screen.MATCH

    def _return_to_menu(self) -> None:
        """Leave the Match behind — finished or abandoned — for the Menu."""
        self._match = None
        self._match_over_age = 0
        self._tick_accumulator = 0.0
        self._audio_state = None
        self._particles.clear()
        self._dissolve_queue = []
        self._menu_selection = 0
        self._screen = Screen.MENU

    # -- Headless smoke run ------------------------------------------------------------------

    def _run_smoke(self, renderer: Renderer, clock: pygame.time.Clock) -> None:
        """Scripted headless check of the whole game (AGENTS.md seam).

        Phases: the duel (steering, wall death, fresh Match, body-touch
        win, head-on tie, head-swap tie), the screen flow (Menu -> name
        entry -> Match, pause freeze, quit to menu, result -> menu, second
        playthrough), the grass checks (generation, body/head-on/swap
        passage, wall-vs-grass), the Power-up checks (spawn, lifetime,
        eating, aura passage/tie/wall/expiry, star rendering, pause-frozen
        timers), the audio checks (synthesis, headless mixer, trigger
        wiring, no-asset sweep), and the visual-FX checks (Fruit kinds, eat
        particles, the disintegration beat, named HUD, long-snake rendering).
        Each phase prints a checkpoint; a failed assertion crashes the run
        (non-zero exit).
        """
        # Deterministic source for every Match started through the flow.
        self._rng = random.Random(SMOKE_SEED)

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

        # Phase 3 — fresh Match: a brand-new Match runs straight across the
        # Arena; the two Snakes never meet.
        self._match = Match.new(rng=random.Random(SMOKE_SEED))
        assert self._match.status is MatchStatus.RUNNING
        assert self._match.tick_count == 0
        assert all(snake.length == START_LENGTH for snake in self._match.snakes)
        for _ in range(SMOKE_TICKS):
            self._match.tick()
            renderer.draw(self._match, self._player_names)
            pygame.display.flip()
            clock.tick(FRAMES_PER_SECOND)
        assert self._match.status is MatchStatus.RUNNING
        print(f"snake2p smoke: fresh match OK (fresh Match ran {SMOKE_TICKS} ticks)")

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

        # Phase 7 — screen flow: Menu -> name entry -> Match. Up/Down move
        # the Menu selection, Enter opens name entry with fresh defaults;
        # typing, the 12-char cap, Backspace and field switching all work,
        # and confirming the second field starts the Match.
        assert self._screen is Screen.MENU
        self._smoke_frames(renderer, clock, 1)  # the Menu renders
        self._handle_key(pygame.K_DOWN)
        assert self._menu_selection == 1
        self._handle_key(pygame.K_UP)
        assert self._menu_selection == 0
        self._handle_key(pygame.K_RETURN)
        assert self._screen is Screen.NAME_ENTRY
        assert self._player_names == list(DEFAULT_PLAYER_NAMES)
        assert self._name_field == 0

        # Typing appends to the active field; the cap holds at 12 chars.
        for key in (pygame.K_n, pygame.K_o, pygame.K_v, pygame.K_a):
            self._handle_key(key)
        assert self._player_names[0] == "Player 1nova"
        self._handle_key(pygame.K_b)  # a 13th character is rejected
        assert self._player_names[0] == "Player 1nova"
        self._handle_key(pygame.K_BACKSPACE)
        assert self._player_names[0] == "Player 1nov"

        # Tab and Up/Down switch fields; Enter on the first field steps to
        # the second, and Enter on the second starts the Match.
        self._handle_key(pygame.K_TAB)
        assert self._name_field == 1
        self._smoke_frames(renderer, clock, 1)  # name entry renders
        self._handle_key(pygame.K_DOWN)
        assert self._name_field == 0
        self._handle_key(pygame.K_UP)
        assert self._name_field == 1
        self._handle_key(pygame.K_RETURN)
        assert self._screen is Screen.MATCH
        assert self._match is not None
        assert self._match.status is MatchStatus.RUNNING
        assert self._match.tick_count == 0
        assert self._player_names[1] == "Player 2"  # the untouched field
        self._smoke_frames(renderer, clock, 1)  # the Match renders live
        print("snake2p smoke: screen flow OK (Menu -> name entry -> Match)")

        # Phase 8 — pause: Esc freezes the Match completely — no ticks, no
        # steering — and Resume carries it on.
        self._smoke_frames(renderer, clock, 16)
        ticks_before_pause = self._match.tick_count
        assert ticks_before_pause > 0
        self._handle_key(pygame.K_ESCAPE)
        assert self._screen is Screen.PAUSED
        self._smoke_frames(renderer, clock, 60)  # a full second of frames
        assert self._screen is Screen.PAUSED
        assert self._match.tick_count == ticks_before_pause  # frozen
        self._handle_key(pygame.K_w)  # steering is ignored while paused
        assert self._match.pending_directions == [None, None]
        self._handle_key(pygame.K_RETURN)  # Resume is the default option
        assert self._screen is Screen.MATCH
        self._smoke_frames(renderer, clock, 16)
        assert self._match.tick_count > ticks_before_pause  # ticking resumed
        print("snake2p smoke: pause OK (Esc froze the Match; Resume resumed it)")

        # Phase 9 — quit to menu: the pause overlay's second option abandons
        # the Match and returns to the Menu.
        self._handle_key(pygame.K_ESCAPE)
        assert self._screen is Screen.PAUSED
        self._handle_key(pygame.K_DOWN)
        assert self._pause_selection == 1
        self._handle_key(pygame.K_RETURN)
        assert self._screen is Screen.MENU
        assert self._match is None  # the abandoned Match is gone
        print("snake2p smoke: quit to menu OK (Match abandoned)")

        # Phase 10 — result: a full playthrough — Start, confirm the names,
        # steer Player 1 into the top Wall — ends in PLAYER_2_WINS. Keys are
        # ignored during the result's grace period; after it, any key
        # returns to the Menu.
        self._handle_key(pygame.K_RETURN)  # Start
        assert self._screen is Screen.NAME_ENTRY
        self._handle_key(pygame.K_RETURN)  # first field confirmed
        self._handle_key(pygame.K_RETURN)  # second field: start the Match
        assert self._screen is Screen.MATCH
        self._handle_key(pygame.K_w)  # Player 1 climbs into the top Wall
        frame_budget = (
            (ARENA_ROWS // 2 + 8) * FRAMES_PER_SECOND // TICKS_PER_SECOND
            + DISINTEGRATION_FRAMES
            + 5  # the disintegration beat precedes the result screen
        )
        for _ in range(frame_budget):
            if self._screen is Screen.RESULT:
                break
            self._smoke_frames(renderer, clock, 1)
        assert self._screen is Screen.RESULT
        assert self._match is not None
        assert self._match.status is MatchStatus.PLAYER_2_WINS

        # The result overlay names the winner (or TIE!) with the final
        # lengths — pinned here so a regression cannot slip through.
        assert _result_title(MatchStatus.PLAYER_1_WINS, ("Ada", "Bob")) == "Ada WINS!"
        assert _result_title(MatchStatus.PLAYER_2_WINS, ("Ada", "Bob")) == "Bob WINS!"
        assert _result_title(MatchStatus.TIE, ("Ada", "Bob")) == "TIE!"
        assert _named_lengths_text(self._match, ("Ada", "Bob")) == (
            f"Ada length: {self._match.snakes[0].length}"
            f"    Bob length: {self._match.snakes[1].length}"
        )

        # The grace period swallows the first keypress ...
        self._handle_key(pygame.K_RETURN)
        assert self._screen is Screen.RESULT
        # ... then any key returns to the Menu.
        self._smoke_frames(renderer, clock, RESULT_GRACE_FRAMES + 2)
        self._handle_key(pygame.K_RETURN)
        assert self._screen is Screen.MENU
        assert self._match is None
        print("snake2p smoke: result OK (PLAYER_2_WINS; any key -> Menu)")

        # Phase 11 — second playthrough: from the Menu, Start -> names ->
        # Match again, with fresh default names; then back to the Menu and
        # the Quit option (and Esc) signal the app to close.
        assert self._screen is Screen.MENU
        self._handle_key(pygame.K_RETURN)
        assert self._screen is Screen.NAME_ENTRY
        assert self._player_names == list(DEFAULT_PLAYER_NAMES)
        self._handle_key(pygame.K_RETURN)
        self._handle_key(pygame.K_RETURN)
        assert self._screen is Screen.MATCH
        assert self._match is not None
        assert self._match.tick_count == 0
        assert all(snake.length == START_LENGTH for snake in self._match.snakes)
        self._smoke_frames(renderer, clock, SMOKE_TICKS)
        assert self._screen is Screen.MATCH
        assert self._match.status is MatchStatus.RUNNING

        self._handle_key(pygame.K_ESCAPE)  # pause, then quit to menu ...
        assert self._screen is Screen.PAUSED
        self._handle_key(pygame.K_DOWN)
        self._handle_key(pygame.K_RETURN)
        assert self._screen is Screen.MENU
        self._handle_key(pygame.K_DOWN)
        assert self._menu_selection == 1
        assert self._handle_key(pygame.K_RETURN) is True  # Quit closes the app
        assert self._handle_key(pygame.K_ESCAPE) is True  # Esc quits from the Menu
        print("snake2p smoke: second playthrough and quit OK")

        # Phase 12 — grass generation: 3–5 patches, each 5–8 cells across at
        # its widest, none on the six starting cells, deterministic per seed,
        # different across seeds.
        seeded = Match.new(rng=random.Random(SMOKE_GRASS_SEED))
        assert seeded.grass == Match.new(rng=random.Random(SMOKE_GRASS_SEED)).grass
        starting = seeded.occupied_cells()
        assert not seeded.grass & starting, "grass covers a starting cell"
        components = _patch_components(seeded.grass)
        assert 3 <= len(components) <= 5, f"expected 3–5 patches, got {len(components)}"
        for patch in components:
            width = len({cell[0] for cell in patch})
            height = len({cell[1] for cell in patch})
            assert 5 <= max(width, height) <= 8, f"patch spans {width}x{height}"
        other = Match.new(rng=random.Random(SMOKE_GRASS_SEED + 1)).grass
        assert other != seeded.grass, "grass layout is fixed across seeds"
        print(
            f"snake2p smoke: grass generation OK "
            f"({len(components)} patches, seeded-deterministic)"
        )

        # Phase 13 — head-to-body on grass: the collision cell is grass, so
        # the touch is nullified and the Match continues.
        self._match = self._scenario(
            [
                Snake.at_start(21, 9, Direction.DOWN),
                Snake.at_start(20, 10, Direction.LEFT),
            ],
            (5, 5),
            grass=frozenset({(21, 10)}),
        )
        self._match.tick()
        assert self._match.status is MatchStatus.RUNNING
        assert self._match.snakes[0].head == (21, 10)
        renderer.draw(self._match, self._player_names)
        pygame.display.flip()
        print("snake2p smoke: grass body passage OK (RUNNING)")

        # Phase 14 — head-on on grass: the Heads pass over each other; no
        # TIE, the Match continues.
        self._match = self._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(12, 10, Direction.LEFT),
            ],
            (50, 40),
            grass=frozenset({(11, 10)}),
        )
        self._match.tick()
        assert self._match.status is MatchStatus.RUNNING
        assert self._match.snakes[0].head == (11, 10)
        assert self._match.snakes[1].head == (11, 10)
        renderer.draw(self._match, self._player_names)
        pygame.display.flip()
        print("snake2p smoke: grass head-on passage OK (RUNNING, not TIE)")

        # Phase 15 — head swap with one grass cell: the exchange passes
        # through (including its incidental Body contact); no TIE.
        self._match = self._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(11, 10, Direction.LEFT),
            ],
            (50, 40),
            grass=frozenset({(11, 10)}),
        )
        self._match.tick()
        assert self._match.status is MatchStatus.RUNNING
        assert self._match.snakes[0].head == (11, 10)
        assert self._match.snakes[1].head == (10, 10)
        renderer.draw(self._match, self._player_names)
        pygame.display.flip()
        print("snake2p smoke: grass swap passage OK (RUNNING)")

        # Phase 16 — walls are never nullified by grass: a Head touching a
        # Wall beside grass still dies.
        self._match = self._scenario(
            [
                Snake.at_start(0, 10, Direction.LEFT),
                Snake.at_start(50, 40, Direction.RIGHT),
            ],
            (45, 26),
            grass=frozenset({(0, 9), (0, 11)}),
        )
        self._match.tick()
        assert self._match.status is MatchStatus.PLAYER_2_WINS
        renderer.draw(self._match, self._player_names)
        pygame.display.flip()
        print("snake2p smoke: wall-vs-grass OK (PLAYER_2_WINS)")

        # Phase 17 — power-up spawn: with the spawn roll forced, one tick
        # places the Power-up on a uniformly random empty cell (grass cells
        # are valid; snake cells and the Fruit's cell are excluded).
        self._match = Match(
            arena=Arena(),
            snakes=[
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(80, 40, Direction.LEFT),
            ],
            fruit=Fruit(cell=(45, 26)),
            rng=_SmokeForcedRng(),
            pending_directions=[None, None],
        )
        self._match.tick()
        assert self._match.powerup is not None
        assert self._match.powerup_ticks == POWERUP_LIFETIME_TICKS
        occupied = self._match.occupied_cells() | {(45, 26)}
        assert self._match.powerup not in occupied
        renderer.draw(self._match, self._player_names)
        pygame.display.flip()
        print("snake2p smoke: power-up spawn OK (empty-cell placement)")

        # Phase 18 — power-up lifetime: an uneaten Power-up vanishes when
        # its countdown reaches zero.
        self._match = self._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(80, 40, Direction.LEFT),
            ],
            (45, 26),
            powerup=(60, 15),
            powerup_ticks=1,
        )
        self._match.tick()
        assert self._match.powerup is None
        print("snake2p smoke: power-up lifetime OK (vanishes uneaten)")

        # Phase 19 — eating: a Head landing on the Power-up consumes it —
        # the Aura arms at full duration, the Power-up clears, and the eater
        # does NOT grow (only Fruit grows).
        self._match = self._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(80, 40, Direction.LEFT),
            ],
            (45, 26),
            powerup=(11, 10),
            powerup_ticks=POWERUP_LIFETIME_TICKS,
        )
        self._match.tick()
        assert self._match.powerup is None
        assert self._match.aura_ticks == (POWERUP_EFFECT_TICKS, 0)
        assert self._match.snakes[0].length == START_LENGTH
        print("snake2p smoke: power-up eat OK (aura armed, no growth)")

        # Phase 20 — aura body passage: the phase-4 geometry (body touch
        # loses) with an active Aura — the touch is nullified.
        self._match = self._scenario(
            [
                Snake.at_start(21, 9, Direction.DOWN),
                Snake.at_start(20, 10, Direction.LEFT),
            ],
            (5, 5),
            aura_ticks=(POWERUP_EFFECT_TICKS, 0),
        )
        self._match.tick()
        assert self._match.status is MatchStatus.RUNNING
        assert self._match.snakes[0].head == (21, 10)
        renderer.draw(self._match, self._player_names)
        pygame.display.flip()
        print("snake2p smoke: aura body passage OK (RUNNING)")

        # Phase 21 — head-on mid-aura: the Aura nullifies Body contact
        # ONLY — Heads meeting in the same cell still tie.
        self._match = self._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(12, 10, Direction.LEFT),
            ],
            (50, 40),
            aura_ticks=(POWERUP_EFFECT_TICKS, POWERUP_EFFECT_TICKS),
        )
        self._match.tick()
        assert self._match.status is MatchStatus.TIE
        print("snake2p smoke: aura head-on tie OK (TIE)")

        # Phase 22 — wall mid-aura: walls still kill while an Aura is
        # active (Player 1 hugging the left Wall with a full Aura).
        self._match = self._scenario(
            [
                Snake.at_start(0, 10, Direction.LEFT),
                Snake.at_start(50, 40, Direction.RIGHT),
            ],
            (45, 26),
            aura_ticks=(POWERUP_EFFECT_TICKS, 0),
        )
        self._match.tick()
        assert self._match.status is MatchStatus.PLAYER_2_WINS
        print("snake2p smoke: aura wall death OK (PLAYER_2_WINS)")

        # Phase 23 — aura expiry: a one-tick Aura protects its last tick and
        # is gone the next; countdowns are independent per snake.
        self._match = self._scenario(
            [
                Snake.at_start(21, 9, Direction.DOWN),
                Snake.at_start(20, 10, Direction.LEFT),
            ],
            (5, 5),
            aura_ticks=(1, 7),
        )
        self._match.tick()
        assert self._match.status is MatchStatus.RUNNING
        assert self._match.aura_ticks == (0, 6)
        print("snake2p smoke: aura expiry OK (protected last tick, then gone)")

        # Phase 24 — star and aura render: one frame with a Power-up in the
        # Arena and both Snakes aura'd; drawing must not crash.
        self._match = self._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(80, 40, Direction.LEFT),
            ],
            (45, 26),
            powerup=(60, 15),
            powerup_ticks=POWERUP_LIFETIME_TICKS,
            aura_ticks=(POWERUP_EFFECT_TICKS, POWERUP_EFFECT_TICKS),
        )
        renderer.draw(self._match, self._player_names)
        pygame.display.flip()
        print("snake2p smoke: power-up star + aura render OK")

        # Phase 25 — synthesis: every sound of the set is produced as a
        # valid 16-bit mono WAV at the synthesis rate, and no two are
        # identical (spec: Audio — procedural, no asset files).
        built = synth.build_all()
        assert set(built) == set(synth.SOUND_NAMES)
        for name, wav_bytes in built.items():
            assert wav_bytes, f"{name} synthesized empty"
            with wave.open(io.BytesIO(wav_bytes), "rb") as wav_file:
                assert wav_file.getnchannels() == 1
                assert wav_file.getsampwidth() == 2
                assert wav_file.getframerate() == synth.SAMPLE_RATE
                assert wav_file.getnframes() > 0
        assert len(set(built.values())) == len(built)
        print(f"snake2p smoke: synthesis OK ({len(built)} sounds, no assets)")

        # Phase 26 — headless mixer: init + preload + the playback path
        # run under the dummy SDL audio driver without crashing.
        player = SfxPlayer()
        assert player.init() is True
        for name in synth.SOUND_NAMES:
            player.play(name)
        assert player.enabled
        pygame.mixer.stop()
        print("snake2p smoke: headless mixer OK (init + playback path)")

        # Phase 27 — trigger wiring: menu/name sounds fire from the key
        # handlers, and match events fire from the state diffing.
        recorder = _RecordingSfx()
        flow_app = App(sfx=recorder)  # no window: keys + diffing only
        flow_app._handle_key(pygame.K_DOWN)
        assert recorder.calls == ["move"]
        flow_app._handle_key(pygame.K_UP)  # back to Start (K_DOWN moved to Quit)
        flow_app._handle_key(pygame.K_RETURN)
        assert recorder.calls[-1] == "select"  # now on name entry
        assert flow_app._screen is Screen.NAME_ENTRY
        flow_app._handle_key(pygame.K_RETURN)
        assert recorder.calls[-1] == "confirm"  # first field confirmed
        flow_app._handle_key(pygame.K_RETURN)
        assert recorder.calls[-1] == "confirm"  # Match started
        assert flow_app._screen is Screen.MATCH

        # Eat: the Fruit sits directly ahead of Player 1's Head.
        flow_app._match = flow_app._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(80, 40, Direction.LEFT),
            ],
            (11, 10),
        )
        flow_app._audio_state = flow_app._audio_snapshot()
        flow_app._match.tick()
        flow_app._play_match_audio()
        assert "eat" in recorder.calls

        # Sparkle: the Power-up sits directly ahead and the Aura arms —
        # while a silent vanish fires nothing.
        flow_app._match = flow_app._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(80, 40, Direction.LEFT),
            ],
            (45, 26),
            powerup=(11, 10),
            powerup_ticks=POWERUP_LIFETIME_TICKS,
        )
        flow_app._audio_state = flow_app._audio_snapshot()
        flow_app._match.tick()
        flow_app._play_match_audio()
        assert recorder.calls[-1] == "sparkle"

        sparkle_count = recorder.calls.count("sparkle")
        flow_app._match = flow_app._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(80, 40, Direction.LEFT),
            ],
            (45, 26),
            powerup=(60, 15),
            powerup_ticks=1,
        )
        flow_app._audio_state = flow_app._audio_snapshot()
        flow_app._match.tick()
        flow_app._play_match_audio()
        assert recorder.calls.count("sparkle") == sparkle_count

        # Death + win: Player 1 steps into the left Wall.
        flow_app._match = flow_app._scenario(
            [
                Snake.at_start(0, 10, Direction.LEFT),
                Snake.at_start(50, 40, Direction.RIGHT),
            ],
            (45, 26),
        )
        flow_app._audio_state = flow_app._audio_snapshot()
        flow_app._match.tick()
        flow_app._play_match_audio()
        assert recorder.calls[-2:] == ["death", "win"]

        # Death + tie: head-on collision.
        flow_app._match = flow_app._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(12, 10, Direction.LEFT),
            ],
            (50, 40),
        )
        flow_app._audio_state = flow_app._audio_snapshot()
        flow_app._match.tick()
        flow_app._play_match_audio()
        assert recorder.calls[-2:] == ["death", "tie"]
        print(
            "snake2p smoke: audio triggers OK "
            "(menu, names, eat, sparkle, death, win, tie)"
        )

        # Phase 28 — no audio asset files anywhere in the repo: every
        # sound is synthesized (ticket 07 criterion).
        repo_root = Path(__file__).resolve().parents[2]
        audio_extensions = {
            ".wav", ".mp3", ".ogg", ".mod", ".it", ".xm", ".flac", ".aiff",
        }
        offenders = [
            path
            for path in repo_root.rglob("*")
            if path.suffix.lower() in audio_extensions
            and ".git" not in path.parts
            and ".venv" not in path.parts
        ]
        assert not offenders, f"audio asset files found: {offenders}"
        print("snake2p smoke: no-asset check OK (repo holds zero audio files)")

        # Phase 29 — Fruit kinds: spawns draw from the six kinds (structural
        # check across seeds), and every kind renders.
        kinds = {
            Match.new(rng=random.Random(1000 + seed)).fruit.kind
            for seed in range(40)
        }
        assert kinds <= set(FRUIT_TYPES), f"unknown kind: {kinds - set(FRUIT_TYPES)}"
        assert len(kinds) >= 2, "only one Fruit kind across 40 seeds"
        for kind in FRUIT_TYPES:
            kind_match = self._scenario(
                [
                    Snake.at_start(10, 10, Direction.RIGHT),
                    Snake.at_start(80, 40, Direction.LEFT),
                ],
                (45, 26),
            )
            kind_match.fruit = Fruit(cell=(45, 26), kind=kind)
            renderer.draw(kind_match, self._player_names)
            pygame.display.flip()
        print(
            f"snake2p smoke: fruit kinds OK "
            f"({len(kinds)} seen across seeds, {len(FRUIT_TYPES)} drawn)"
        )

        # Phase 30 — eat particles: the diff detector bursts the Fruit's
        # color at the eaten cell.
        self._particles.clear()
        self._match = self._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(80, 40, Direction.LEFT),
            ],
            (11, 10),
        )
        self._audio_state = self._audio_snapshot()
        self._match.tick()
        self._play_match_audio()
        assert self._particles.count > 0
        print("snake2p smoke: eat particles OK (burst spawned)")

        # Phase 31 — disintegration beat: terminal status enters the
        # DISINTEGRATING screen (the loser dissolves; input is ignored),
        # bursts fire on a stagger, and RESULT appears after ~1 second.
        self._particles.clear()
        self._screen = Screen.MATCH
        self._match = self._scenario(
            [
                Snake.at_start(0, 10, Direction.LEFT),
                Snake.at_start(50, 40, Direction.RIGHT),
            ],
            (45, 26),
        )
        self._audio_state = self._audio_snapshot()
        self._match.tick()
        assert self._match.status is MatchStatus.PLAYER_2_WINS
        self._update()  # MATCH -> DISINTEGRATING (queues the dissolve)
        assert self._screen is Screen.DISINTEGRATING
        # Player 1 hit the Wall: exactly its segments are queued.
        assert len(self._dissolve_queue) == self._match.snakes[0].length
        for _ in range(10):
            self._update()
        assert self._particles.count > 0  # the sweep has fired
        for _ in range(DISINTEGRATION_FRAMES - 11):
            self._update()
            assert self._screen is Screen.DISINTEGRATING
        self._update()
        assert self._screen is Screen.RESULT
        renderer.draw(
            self._match, self._player_names, particles=self._particles
        )
        pygame.display.flip()
        print("snake2p smoke: disintegration beat OK (loser dissolved, ~1s to result)")

        # Phase 32 — a TIE dissolves BOTH Snakes.
        self._particles.clear()
        self._screen = Screen.MATCH
        self._match = self._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(12, 10, Direction.LEFT),
            ],
            (50, 40),
        )
        self._audio_state = self._audio_snapshot()
        self._match.tick()
        assert self._match.status is MatchStatus.TIE
        self._update()  # MATCH -> DISINTEGRATING (queues BOTH Snakes)
        assert self._screen is Screen.DISINTEGRATING
        total_length = sum(snake.length for snake in self._match.snakes)
        assert len(self._dissolve_queue) == total_length
        for _ in range(DISINTEGRATION_FRAMES + 2):
            self._update()
        assert self._screen is Screen.RESULT
        print("snake2p smoke: tie disintegration OK (both Snakes queued)")

        # Phase 33 — named HUD + long-snake rendering: the live HUD shows
        # Player Names with lengths, and a 25-segment Snake draws through
        # the rounded/gradient path without crashing.
        long_snake = Snake(
            segments=tuple((25 - offset, 10) for offset in range(25)),
            direction=Direction.RIGHT,
        )
        self._screen = Screen.MATCH
        self._match = self._scenario(
            [long_snake, Snake.at_start(80, 40, Direction.LEFT)],
            (45, 26),
        )
        self._render(renderer)
        pygame.display.flip()
        assert _named_lengths_text(self._match, ("Ada", "Bob")) == (
            "Ada length: 25    Bob length: 3"
        )
        print("snake2p smoke: named HUD + long-snake render OK")

        # Phase 34 — pause freezes the Power-up timers: the tick-domain
        # countdowns hold while paused and resume when play resumes
        # (spec: Power-up; the ticket-06 criterion, made explicit).
        self._screen = Screen.MATCH
        self._match = self._scenario(
            [
                Snake.at_start(10, 10, Direction.RIGHT),
                Snake.at_start(80, 40, Direction.LEFT),
            ],
            (45, 26),
            powerup=(60, 15),
            powerup_ticks=50,
            aura_ticks=(50, 0),
        )
        self._handle_key(pygame.K_ESCAPE)  # pause
        assert self._screen is Screen.PAUSED
        frozen = (
            self._match.powerup,
            self._match.powerup_ticks,
            self._match.aura_ticks,
        )
        self._smoke_frames(renderer, clock, 60)
        assert (
            self._match.powerup,
            self._match.powerup_ticks,
            self._match.aura_ticks,
        ) == frozen
        self._handle_key(pygame.K_ESCAPE)  # resume
        assert self._screen is Screen.MATCH
        self._smoke_frames(renderer, clock, 16)
        assert self._match.powerup_ticks < 50  # the countdown resumed
        print("snake2p smoke: pause-freeze power-up timers OK")

    def _smoke_frames(
        self, renderer: Renderer, clock: pygame.time.Clock, count: int
    ) -> None:
        """Run ``count`` frames of the live loop minus event handling."""
        for _ in range(count):
            self._pump_ticks(1.0 / FRAMES_PER_SECOND)
            self._update()
            self._render(renderer)
            pygame.display.flip()
            clock.tick(FRAMES_PER_SECOND)

    @staticmethod
    def _scenario(
        snakes: list[Snake],
        fruit_cell: tuple[int, int],
        grass: frozenset[Cell] = frozenset(),
        powerup: Cell | None = None,
        powerup_ticks: int = 0,
        aura_ticks: tuple[int, int] = (0, 0),
    ) -> Match:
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
            grass=grass,
            powerup=powerup,
            powerup_ticks=powerup_ticks,
            aura_ticks=aura_ticks,
        )
