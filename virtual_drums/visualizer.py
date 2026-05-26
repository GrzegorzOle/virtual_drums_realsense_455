"""OpenCV visualisation helpers for Virtual Drums.

All functions modify *frame* **in place** and return ``None``.
"""
from __future__ import annotations

from typing import List, Optional

import cv2
import numpy as np

from .drum_kit import DrumZone
from .pose_tracker import LandmarkPoint

_FONT = cv2.FONT_HERSHEY_SIMPLEX

# Alpha blending weights
_ZONE_FILL_ALPHA: float = 0.20   # normal zone fill opacity
_HIT_FLASH_ALPHA: float = 0.55   # extra fill opacity when a zone is active

# Colours (BGR)
_WHITE = (255, 255, 255)
_BLACK = (0, 0, 0)


def draw_zones(
    frame: np.ndarray,
    zones: List[DrumZone],
    active_zone: Optional[DrumZone] = None,
) -> None:
    """Draw semi-transparent drum zone rectangles on *frame*.

    Active zones receive an extra brightness flash to give visual feedback
    when a hit is detected.

    Args:
        frame: BGR image array (modified in place).
        zones: List of :class:`~virtual_drums.drum_kit.DrumZone` instances.
        active_zone: The zone currently being triggered (may be ``None``).
    """
    h, w = frame.shape[:2]

    # --- Draw all zone fills in one blend pass ---
    overlay = frame.copy()
    for zone in zones:
        pt1, pt2 = _zone_rect(zone, w, h)
        cv2.rectangle(overlay, pt1, pt2, zone.color, thickness=-1)
    cv2.addWeighted(overlay, _ZONE_FILL_ALPHA, frame, 1.0 - _ZONE_FILL_ALPHA, 0, frame)

    # --- Flash the active zone ---
    if active_zone is not None:
        pt1, pt2 = _zone_rect(active_zone, w, h)
        flash = frame.copy()
        cv2.rectangle(flash, pt1, pt2, active_zone.color, thickness=-1)
        cv2.addWeighted(flash, _HIT_FLASH_ALPHA, frame, 1.0 - _HIT_FLASH_ALPHA, 0, frame)

    # --- Draw borders and labels ---
    for zone in zones:
        pt1, pt2 = _zone_rect(zone, w, h)
        is_active = zone is active_zone
        border_thickness = 3 if is_active else 1
        cv2.rectangle(frame, pt1, pt2, zone.color, thickness=border_thickness)
        cv2.putText(
            frame, zone.name,
            (pt1[0] + 6, pt1[1] + 22),
            _FONT, 0.55, zone.color, 1, cv2.LINE_AA,
        )


def draw_landmarks(
    frame: np.ndarray,
    points: List[LandmarkPoint],
    active_zone: Optional[DrumZone] = None,
    active_landmark: Optional[str] = None,
) -> None:
    """Draw circles for each tracked landmark on *frame*.

    The landmark that just triggered a hit is rendered in the zone's colour;
    all others are drawn in white.

    Args:
        frame: BGR image array (modified in place).
        points: Tracked :class:`~virtual_drums.pose_tracker.LandmarkPoint`\\ s.
        active_zone: Zone that was most recently triggered.
        active_landmark: Name of the landmark that triggered the hit.
    """
    h, w = frame.shape[:2]

    for pt in points:
        if pt.visibility < 0.3:
            continue  # skip landmarks that are likely occluded

        cx = int(pt.x * w)
        cy = int(pt.y * h)
        hit = pt.name == active_landmark and active_zone is not None
        colour = active_zone.color if hit else _WHITE

        cv2.circle(frame, (cx, cy), radius=10, color=colour, thickness=-1)
        cv2.circle(frame, (cx, cy), radius=10, color=_BLACK, thickness=1)


def draw_hud(frame: np.ndarray) -> None:
    """Draw a minimal heads-up display (instructions) on *frame*.

    Args:
        frame: BGR image array (modified in place).
    """
    cv2.putText(
        frame,
        "Virtual Drums  |  press 'q' to quit",
        (10, 28),
        _FONT, 0.65, _WHITE, 2, cv2.LINE_AA,
    )


# --------------------------------------------------------------------------- #
# Internal helpers                                                             #
# --------------------------------------------------------------------------- #

def _zone_rect(
    zone: DrumZone,
    frame_w: int,
    frame_h: int,
) -> tuple[tuple[int, int], tuple[int, int]]:
    """Convert normalised zone bounds to pixel rectangle corners."""
    return (
        (int(zone.x_min * frame_w), int(zone.y_min * frame_h)),
        (int(zone.x_max * frame_w), int(zone.y_max * frame_h)),
    )
