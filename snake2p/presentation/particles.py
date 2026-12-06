"""Minimal particle system: eat bursts and Snake disintegration (ticket 08).

Presentation-only decoration — pixels with simple physics (velocity,
gravity, life) drawn on a cached SRCALPHA layer. The cap keeps the 60fps
budget safe even during a full-Arena dissolve.
"""

import math
import random

import pygame

#: Downward pull (px/s^2) on particles after a burst.
GRAVITY = 260.0


class _Particle:
    """One decorative pixel."""

    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color")

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        life: float,
        color: tuple[int, int, int],
    ) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.color = color


class ParticleSystem:
    """A capped pool of short-lived particles with gravity and fade."""

    def __init__(self, cap: int = 400) -> None:
        self._particles: list[_Particle] = []
        self._cap = cap
        self._layer: pygame.Surface | None = None

    @property
    def count(self) -> int:
        """Live particle count (smoke assertions)."""
        return len(self._particles)

    def clear(self) -> None:
        """Drop every live particle."""
        self._particles.clear()

    def burst(
        self,
        center: tuple[int, int],
        color: tuple[int, int, int],
        count: int = 10,
        speed: float = 95.0,
        life: float = 0.7,
    ) -> None:
        """Spawn ``count`` particles radiating from ``center`` (pixels).

        Velocities carry a slight upward bias so bursts pop before gravity
        pulls them back; per-particle life jitter makes the cloud dissipate
        organically.
        """
        for _ in range(count):
            angle = random.uniform(0.0, math.tau)
            magnitude = random.uniform(speed * 0.35, speed)
            self._add(
                _Particle(
                    x=float(center[0]),
                    y=float(center[1]),
                    vx=magnitude * math.cos(angle),
                    vy=magnitude * math.sin(angle) - 30.0,
                    life=random.uniform(life * 0.6, life * 1.2),
                    color=color,
                )
            )

    def update(self, dt: float) -> None:
        """Advance physics one frame; expired particles are dropped."""
        alive: list[_Particle] = []
        for particle in self._particles:
            particle.x += particle.vx * dt
            particle.y += particle.vy * dt
            particle.vy += GRAVITY * dt
            particle.life -= dt
            if particle.life > 0.0:
                alive.append(particle)
        self._particles = alive

    def draw(self, surface: pygame.Surface) -> None:
        """Blit live particles onto ``surface`` with life-based alpha fade."""
        if not self._particles:
            return
        size = surface.get_size()
        if self._layer is None or self._layer.get_size() != size:
            self._layer = pygame.Surface(size, pygame.SRCALPHA)
        self._layer.fill((0, 0, 0, 0))
        for particle in self._particles:
            fraction = max(0.0, particle.life / particle.max_life)
            radius = max(1, int(round(3.0 * fraction)))
            alpha = int(230 * fraction)
            pygame.draw.circle(
                self._layer,
                (*particle.color, alpha),
                (int(round(particle.x)), int(round(particle.y))),
                radius,
            )
        surface.blit(self._layer, (0, 0))

    def _add(self, particle: _Particle) -> None:
        if len(self._particles) >= self._cap:
            self._particles.pop(0)  # drop the oldest to stay in budget
        self._particles.append(particle)