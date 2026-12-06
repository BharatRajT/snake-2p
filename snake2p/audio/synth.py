"""Procedural SFX synthesis — pure stdlib, no pygame, no asset files.

Every sound in Snake 2P is generated here as 16-bit mono PCM WAV bytes
(spec: Audio — procedurally synthesized; no licensed or external assets).
The presentation layer (snake2p/presentation/sfx.py) loads them into
pygame.mixer; headless launches (dummy audio driver) run the same code
path, so the smoke check verifies synthesis without a sound card.

Design: short tones with fast attack and exponential decay, composed into
multi-note cues by concatenation. SAMPLE_RATE is 22050 Hz — ample for the
blips and jingles below, and small enough to synthesize in microseconds.
"""

import io
import math
import struct
import wave

#: Synthesis rate (Hz) for every cue; 16-bit mono.
SAMPLE_RATE = 22050

#: The sound set (spec: Audio): menu move/select, Player Name confirm,
#: eat, Power-up sparkle, death, win jingle, and tie tone.
SOUND_NAMES: tuple[str, ...] = (
    "move",
    "select",
    "confirm",
    "eat",
    "sparkle",
    "death",
    "win",
    "tie",
)


def build_all() -> dict[str, bytes]:
    """Synthesize every sound: name -> 16-bit mono WAV bytes."""
    builders = {
        "move": _menu_move,
        "select": _menu_select,
        "confirm": _name_confirm,
        "eat": _eat,
        "sparkle": _sparkle,
        "death": _death,
        "win": _win_jingle,
        "tie": _tie_tone,
    }
    assert tuple(builders) == SOUND_NAMES
    return {name: _wav(builder()) for name, builder in builders.items()}


# -- Cues ----------------------------------------------------------------------


def _menu_move() -> list[float]:
    """Short navigation blip."""
    return _tone(880.0, 0.05, 0.5)


def _menu_select() -> list[float]:
    """Two-step ascending confirmation blip."""
    return _concat(_tone(660.0, 0.05, 0.5), _gap(0.012), _tone(990.0, 0.07, 0.5))


def _name_confirm() -> list[float]:
    """Brighter two-step ascending cue for a confirmed Player Name."""
    return _concat(
        _tone(784.0, 0.055, 0.5), _gap(0.012), _tone(1047.0, 0.08, 0.5)
    )


def _eat() -> list[float]:
    """Rising glup — the Head sweeps upward as it takes the Fruit."""
    return _tone(300.0, 0.075, 0.55, sweep_to=680.0)


def _sparkle() -> list[float]:
    """Three high shimmering notes for eating the Power-up."""
    return _concat(
        _tone(1568.0, 0.045, 0.4),
        _gap(0.008),
        _tone(2093.0, 0.045, 0.4),
        _gap(0.008),
        _tone(2637.0, 0.06, 0.4),
    )


def _death() -> list[float]:
    """Descending wail — a Snake meets its end."""
    return _concat(
        _tone(420.0, 0.22, 0.5, sweep_to=95.0),
        _gap(0.01),
        _tone(140.0, 0.1, 0.35),
    )


def _win_jingle() -> list[float]:
    """Four-note ascending fanfare (C5 E5 G5 C6)."""
    cue: list[float] = []
    for index, freq in enumerate((523.25, 659.25, 784.0, 1046.5)):
        if index:
            cue.extend(_gap(0.018))
        cue.extend(_tone(freq, 0.09 if index < 3 else 0.16, 0.5))
    return cue


def _tie_tone() -> list[float]:
    """Two neutral descending tones — neither Player wins."""
    return _concat(_tone(440.0, 0.11, 0.45), _gap(0.02), _tone(349.23, 0.14, 0.45))


# -- Synthesis primitives --------------------------------------------------------


def _tone(
    freq: float,
    duration: float,
    volume: float,
    sweep_to: float | None = None,
) -> list[float]:
    """One tone: fast attack, exponential decay, optional frequency sweep.

    Phase accumulates per sample so sweeps stay smooth.
    """
    count = max(1, int(SAMPLE_RATE * duration))
    attack = max(1, int(SAMPLE_RATE * 0.006))
    samples: list[float] = []
    phase = 0.0
    for i in range(count):
        frac = i / count
        frequency = freq if sweep_to is None else freq + (sweep_to - freq) * frac
        phase += 2.0 * math.pi * frequency / SAMPLE_RATE
        envelope = min(1.0, i / attack) * math.exp(-3.2 * frac)
        samples.append(math.sin(phase) * volume * envelope)
    return samples


def _gap(duration: float) -> list[float]:
    """Silence between cue notes."""
    return [0.0] * max(0, int(SAMPLE_RATE * duration))


def _concat(*tracks: list[float]) -> list[float]:
    """Concatenate cue segments into one sample track."""
    return [sample for track in tracks for sample in track]


def _wav(samples: list[float]) -> bytes:
    """Pack float samples in [-1, 1] into 16-bit mono WAV bytes."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(
            b"".join(struct.pack("<h", _to_int16(sample)) for sample in samples)
        )
    return buffer.getvalue()


def _to_int16(value: float) -> int:
    """Clamp a float sample to the 16-bit PCM range."""
    return max(-32768, min(32767, int(round(value * 32767))))