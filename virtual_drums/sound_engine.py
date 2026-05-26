"""Synthesised drum sounds using NumPy waveforms and pygame.

All sounds are generated programmatically — no external audio files are
required.  The mixer is initialised in mono 16-bit mode at 44 100 Hz.
"""
from __future__ import annotations

from typing import Dict

import numpy as np
import pygame

_SAMPLE_RATE: int = 44_100


# --------------------------------------------------------------------------- #
# Internal waveform generators                                                 #
# --------------------------------------------------------------------------- #

def _envelope(t: np.ndarray, decay: float) -> np.ndarray:
    """Exponential decay envelope."""
    return np.exp(-decay * t)


def _kick(duration: float = 0.50) -> np.ndarray:
    """Low-frequency sine with a pitch-drop sweep for a punchy kick drum."""
    t = np.linspace(0, duration, int(_SAMPLE_RATE * duration), endpoint=False)
    # Frequency sweeps from ~150 Hz down to ~50 Hz
    freq = 150.0 * np.exp(-t * 15.0) + 50.0
    phase = 2.0 * np.pi * np.cumsum(freq / _SAMPLE_RATE)
    wave = np.sin(phase)
    return wave * _envelope(t, decay=8.0)


def _snare(duration: float = 0.25) -> np.ndarray:
    """Mix of a pitched tone and broadband noise for a classic snare."""
    rng = np.random.default_rng(seed=42)
    t = np.linspace(0, duration, int(_SAMPLE_RATE * duration), endpoint=False)
    tone = np.sin(2.0 * np.pi * 185.0 * t) * 0.40
    noise = rng.uniform(-1.0, 1.0, len(t)) * 0.60
    wave = tone + noise
    return wave * _envelope(t, decay=22.0)


def _hihat(duration: float = 0.08) -> np.ndarray:
    """Broadband noise with a very fast decay for a tight closed hi-hat."""
    rng = np.random.default_rng(seed=7)
    t = np.linspace(0, duration, int(_SAMPLE_RATE * duration), endpoint=False)
    noise = rng.uniform(-1.0, 1.0, len(t))
    return noise * _envelope(t, decay=60.0)


def _crash(duration: float = 1.20) -> np.ndarray:
    """Broadband noise with a slow decay for an open crash cymbal."""
    rng = np.random.default_rng(seed=13)
    t = np.linspace(0, duration, int(_SAMPLE_RATE * duration), endpoint=False)
    noise = rng.uniform(-1.0, 1.0, len(t)) * 0.70
    shimmer = np.sin(2.0 * np.pi * 900.0 * t) * 0.30
    wave = noise + shimmer
    return wave * _envelope(t, decay=3.0)


def _tom(freq: float = 120.0, duration: float = 0.35) -> np.ndarray:
    """Pitched sine with decay for a floor tom or rack tom."""
    t = np.linspace(0, duration, int(_SAMPLE_RATE * duration), endpoint=False)
    wave = np.sin(2.0 * np.pi * freq * t)
    return wave * _envelope(t, decay=10.0)


# --------------------------------------------------------------------------- #
# Public API                                                                   #
# --------------------------------------------------------------------------- #

def init_mixer() -> None:
    """Initialise the pygame mixer for mono 16-bit audio at 44 100 Hz.

    Must be called before :func:`create_sounds` or any sound playback.
    """
    pygame.mixer.init(frequency=_SAMPLE_RATE, size=-16, channels=1, buffer=512)


def _to_sound(wave: np.ndarray) -> pygame.mixer.Sound:
    """Normalise *wave* to 16-bit integers and wrap it in a pygame Sound."""
    # Normalise to avoid clipping, then scale to int16 range
    peak = np.max(np.abs(wave))
    if peak > 0:
        wave = wave / peak
    samples = (wave * 32_767).astype(np.int16)
    return pygame.sndarray.make_sound(samples)


def create_sounds() -> Dict[str, pygame.mixer.Sound]:
    """Create and return all synthesised drum sounds.

    Returns:
        A dictionary mapping sound key → :class:`pygame.mixer.Sound`.
        Keys: ``"kick"``, ``"snare"``, ``"hihat"``, ``"crash"``,
        ``"tom_hi"``, ``"tom_lo"``.
    """
    return {
        "kick":   _to_sound(_kick()),
        "snare":  _to_sound(_snare()),
        "hihat":  _to_sound(_hihat()),
        "crash":  _to_sound(_crash()),
        "tom_hi": _to_sound(_tom(freq=200.0)),
        "tom_lo": _to_sound(_tom(freq=100.0)),
    }
