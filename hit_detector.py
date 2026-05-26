"""
hit_detector.py – Hit detection.

HANDS (wrists) – zone ENTRY detection:
  A hit is registered when a wrist enters an ellipse while moving downward
  (dy >= HAND_ENTRY_THRESHOLD). Works well for overhead striking motions.

FEET (ankles) – velocity detection inside pedal zone:
  A hit is registered when an ankle IS inside a PEDAL_ZONE and moves downward
  (dy >= FOOT_VELOCITY_THRESHOLD). Feet may rest inside the zone, so entry
  detection is not used here. Cooldown prevents multiple triggers.
"""

import time
from typing import Dict, Tuple, Set
from config import (DRUM_ZONES, PEDAL_ZONES,
                    HAND_ENTRY_THRESHOLD, FOOT_VELOCITY_THRESHOLD,
                    HIT_COOLDOWN_MS)
from pose_tracker import BodyState

# Combined zone list for cooldown management
_ALL_ZONES = list(DRUM_ZONES.keys()) + list(PEDAL_ZONES.keys())


class HitDetector:
    def __init__(self):
        self._prev:     Dict[str, Tuple[int, int]] = {}
        # Zones the wrist occupied in the previous frame (for entry detection)
        self._wrist_in: Dict[str, Set[str]] = {
            "wrist_l": set(), "wrist_r": set(),
        }
        self._last_hit: Dict[str, float] = {k: 0.0 for k in _ALL_ZONES}

    def _in_ellipse(self, px: int, py: int, zone: Tuple) -> bool:
        cx, cy, rx, ry = zone
        return ((px - cx) ** 2 / rx ** 2 + (py - cy) ** 2 / ry ** 2) <= 1.0

    def _cooldown_ok(self, name: str) -> bool:
        now = time.time() * 1000
        if now - self._last_hit[name] > HIT_COOLDOWN_MS:
            self._last_hit[name] = now
            return True
        return False

    # ── Hands ─────────────────────────────────────────────────────────────────
    def _check_wrists(self, state: BodyState) -> list:
        """Detect wrist entering a drum zone from above."""
        hits = []
        for key, pt in [("wrist_l", state.wrist_l), ("wrist_r", state.wrist_r)]:
            px, py = pt
            prev_y = self._prev.get(key, pt)[1]
            dy = py - prev_y          # > 0 = moving downward
            self._prev[key] = pt

            currently_in: Set[str] = set()
            for name, zone in DRUM_ZONES.items():
                if self._in_ellipse(px, py, zone):
                    currently_in.add(name)

            # Entry = inside now, was not inside before
            for name in currently_in - self._wrist_in[key]:
                if dy >= HAND_ENTRY_THRESHOLD and self._cooldown_ok(name):
                    hits.append(name)

            self._wrist_in[key] = currently_in
        return hits

    # ── Feet ──────────────────────────────────────────────────────────────────
    def _check_ankles(self, state: BodyState) -> list:
        """Detect ankle velocity inside a pedal zone (foot may stay in zone)."""
        hits = []
        for key, pt in [("ankle_l", state.ankle_l), ("ankle_r", state.ankle_r)]:
            px, py = pt
            prev_y = self._prev.get(key, pt)[1]
            dy = py - prev_y          # > 0 = moving downward
            self._prev[key] = pt

            if dy < FOOT_VELOCITY_THRESHOLD:
                continue              # motion too small

            for name, zone in PEDAL_ZONES.items():
                if self._in_ellipse(px, py, zone) and self._cooldown_ok(name):
                    hits.append(name)
        return hits

    # ── Main method ───────────────────────────────────────────────────────────
    def update(self, state: BodyState) -> list:
        hits = self._check_wrists(state) + self._check_ankles(state)
        return hits
