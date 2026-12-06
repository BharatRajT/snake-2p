"""pygame.mixer wrapper: synthesized SFX, preloaded, fire-and-forget.

Synthesis lives in snake2p/audio/synth.py (pure stdlib); this module owns
the mixer lifecycle and playback. If mixer initialization fails on a
machine with no audio device, the player degrades to silence — the game
never crashes over sound, and headless launches (dummy audio driver)
exercise the full path (spec: Audio; ticket 07).
"""

import io

import pygame

from snake2p.audio import synth
from snake2p.config import SFX_VOLUME


class SfxPlayer:
    """Preloaded synthesized sounds with graceful degradation."""

    def __init__(self) -> None:
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._enabled = False

    @property
    def enabled(self) -> bool:
        """True when the mixer is live and every sound is preloaded."""
        return self._enabled

    def init(self) -> bool:
        """Init the mixer (once) and preload every synthesized sound.

        Returns True when audio is live; False (and silent) when no audio
        device is available. Never raises for missing audio.
        """
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=synth.SAMPLE_RATE, size=-16, channels=1)
            for name, wav_bytes in synth.build_all().items():
                sound = pygame.mixer.Sound(file=io.BytesIO(wav_bytes))
                sound.set_volume(SFX_VOLUME)
                self._sounds[name] = sound
            self._enabled = True
        except pygame.error:
            self._enabled = False
        return self._enabled

    def play(self, name: str) -> None:
        """Fire-and-forget playback; unknown names and silent mode no-op."""
        if not self._enabled:
            return
        sound = self._sounds.get(name)
        if sound is not None:
            sound.play()