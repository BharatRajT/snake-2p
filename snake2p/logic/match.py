"""The Match state machine — the logic layer's public surface.

One round of play (GLOSSARY: Match). The presentation layer pumps tick() at
TICKS_PER_SECOND; everything a Match needs to advance lives here, pygame-free.
"""

from dataclasses import dataclass, field

from snake2p.logic.arena import Arena


@dataclass
class Match:
    """One round of play.

    Skeleton scope: the Match owns its Arena and counts ticks. Snake
    movement, Fruit, Grass Patches, Power-ups and outcomes resolve inside
    tick() in later tickets.
    """

    arena: Arena = field(default_factory=Arena)
    tick_count: int = 0

    def tick(self) -> None:
        """Advance the Match by one tick (~1/8 s of play at 8 ticks/sec)."""
        self.tick_count += 1