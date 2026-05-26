"""Drum zone definitions and downward-velocity hit detection.

Zones are defined in normalised screen coordinates ([0, 1] for both axes).
A hit is registered when a tracked body point moves *downward* into a zone
with a vertical velocity that meets or exceeds the zone's threshold.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import pygame


@dataclass
class DrumZone:
    """A rectangular screen region that triggers a drum sound on downward entry.

    Attributes:
        name: Human-readable label shown in the visualiser.
        sound_key: Key into the :func:`~virtual_drums.sound_engine.create_sounds`
            dictionary.
        x_min / x_max: Horizontal bounds in normalised coordinates.
        y_min / y_max: Vertical bounds in normalised coordinates.
        color: BGR tuple used for the zone overlay.
        velocity_threshold: Minimum downward displacement per frame (normalised)
            needed to count as a hit.
        cooldown: Minimum seconds between consecutive hits on this zone to
            prevent retriggering.
    """

    name: str
    sound_key: str
    x_min: float
    x_max: float
    y_min: float
    y_max: float
    color: Tuple[int, int, int]
    velocity_threshold: float = 0.008
    cooldown: float = 0.25
    _last_hit: float = field(default=0.0, init=False, repr=False)

    def contains(self, x: float, y: float) -> bool:
        """Return ``True`` if the normalised point *(x, y)* is inside this zone."""
        return self.x_min <= x <= self.x_max and self.y_min <= y <= self.y_max

    def try_hit(self, sounds: Dict[str, pygame.mixer.Sound]) -> bool:
        """Play the associated sound if the cooldown period has elapsed.

        Returns:
            ``True`` if the sound was played, ``False`` if still in cooldown.
        """
        now = time.monotonic()
        if now - self._last_hit >= self.cooldown:
            self._last_hit = now
            sounds[self.sound_key].play()
            return True
        return False


def default_zones() -> List[DrumZone]:
    """Return the default five-zone virtual drum-kit layout.

    Layout (mirrored/natural view from camera):

    +---------+-------+---------+
    | Hi-Hat  | Snare |  Crash  |
    +---------+-------+---------+
    |   Bass L        |  Bass R |
    +-----------------+---------+
    """
    return [
        DrumZone(
            name="Hi-Hat",
            sound_key="hihat",
            x_min=0.05, x_max=0.28,
            y_min=0.25, y_max=0.68,
            color=(30, 215, 255),   # orange-yellow
        ),
        DrumZone(
            name="Snare",
            sound_key="snare",
            x_min=0.36, x_max=0.58,
            y_min=0.30, y_max=0.72,
            color=(80, 80, 255),    # red
        ),
        DrumZone(
            name="Crash",
            sound_key="crash",
            x_min=0.65, x_max=0.88,
            y_min=0.20, y_max=0.62,
            color=(255, 200, 0),    # cyan
        ),
        DrumZone(
            name="Bass L",
            sound_key="kick",
            x_min=0.05, x_max=0.44,
            y_min=0.78, y_max=1.00,
            color=(60, 180, 60),    # green
        ),
        DrumZone(
            name="Bass R",
            sound_key="kick",
            x_min=0.52, x_max=0.90,
            y_min=0.78, y_max=1.00,
            color=(60, 180, 60),    # green
        ),
    ]


class HitDetector:
    """Detects when tracked body points move downward into drum zones.

    One :class:`HitDetector` instance is shared for all tracked landmarks.
    It remembers the previous *y* position of each landmark and computes the
    downward displacement (Δy) on each call to :meth:`update`.

    Example::

        detector = HitDetector(default_zones())
        for pt in pose_tracker.process(frame):
            zone = detector.update(pt.name, pt.x, pt.y, sounds)
            if zone:
                print(f"{pt.name} hit {zone.name}!")
    """

    def __init__(self, zones: List[DrumZone]) -> None:
        self.zones = zones
        self._prev_y: Dict[str, float] = {}

    def update(
        self,
        landmark_name: str,
        x: float,
        y: float,
        sounds: Dict[str, pygame.mixer.Sound],
    ) -> Optional[DrumZone]:
        """Process one landmark position and fire a hit if appropriate.

        Args:
            landmark_name: Unique identifier for the landmark (e.g.
                ``"left_wrist"``).
            x: Normalised horizontal position of the landmark.
            y: Normalised vertical position of the landmark.
            sounds: Sound dictionary from
                :func:`~virtual_drums.sound_engine.create_sounds`.

        Returns:
            The :class:`DrumZone` that was triggered, or ``None``.
        """
        dy = y - self._prev_y.get(landmark_name, y)
        self._prev_y[landmark_name] = y

        for zone in self.zones:
            if zone.contains(x, y) and dy >= zone.velocity_threshold:
                if zone.try_hit(sounds):
                    return zone
        return None
