"""
overlay.py – Drum kit graphic overlay on top of the camera frame.
Automatically scales to the current frame size.
"""

import cv2
import numpy as np
import time
from config import DRUM_ZONES, PEDAL_ZONES, OVERLAY_ALPHA, HIT_FLASH_MS

ZONE_COLORS = {
    "hi_hat":      (200, 200,  40),
    "crash_left":  (180, 180,  40),
    "ride":        (200, 200,  40),
    "crash_right": (180, 180,  40),
    "tom_hi":      ( 50, 120, 220),
    "tom_mid":     ( 50, 120, 220),
    "snare":       ( 50, 200, 100),
    "tom_floor":   ( 60, 140, 220),
    "bass_drum":   ( 30,  30, 200),
}
PEDAL_COLORS = {
    "bass_drum":    (  0, 160, 255),
    "hi_hat_pedal": (  0, 210, 210),
}
FLASH_COLOR = (0, 240, 255)

# Reference resolution matching config.py zones (1280×720)
_REF_W = 1280
_REF_H = 720


class DrumOverlay:
    def __init__(self, drum_img_path: str):
        img = cv2.imread(drum_img_path)
        self._drum_img_src = img          # original – scaled dynamically
        if img is None:
            print(f"[Overlay] Image not found: {drum_img_path}")
        self._flash_until: dict = {
            **{k: 0.0 for k in DRUM_ZONES},
            **{k: 0.0 for k in PEDAL_ZONES},
        }
        self._cached_bg   = None
        self._cached_size = (0, 0)

    def _get_bg(self, w: int, h: int) -> np.ndarray:
        """Return drum image scaled to (w, h) – cached."""
        if (w, h) != self._cached_size:
            if self._drum_img_src is not None:
                self._cached_bg = cv2.resize(self._drum_img_src, (w, h))
            else:
                self._cached_bg = np.zeros((h, w, 3), np.uint8)
            self._cached_size = (w, h)
        return self._cached_bg

    def _scale_zone(self, zone: tuple, w: int, h: int) -> tuple:
        """Convert zone from reference resolution to current frame size."""
        cx, cy, rx, ry = zone
        sx = w / _REF_W
        sy = h / _REF_H
        return (int(cx * sx), int(cy * sy),
                int(rx * sx), int(ry * sy))

    def trigger_flash(self, zone_names: list):
        now = time.time() * 1000
        for z in zone_names:
            if z in self._flash_until:
                self._flash_until[z] = now + HIT_FLASH_MS

    def draw(self, frame: np.ndarray,
             show_camera: bool = True,
             show_zones:  bool = True,
             seg_mask:    np.ndarray = None) -> np.ndarray:
        h, w = frame.shape[:2]
        now = time.time() * 1000

        bg = self._get_bg(w, h)

        if seg_mask is not None and show_camera:
            # ── Background removal mode ───────────────────────────────────────
            # seg_mask is in 1280×720 space – rescale to frame size
            mask  = cv2.resize(seg_mask, (w, h), interpolation=cv2.INTER_LINEAR)
            alpha = np.clip(mask, 0.0, 1.0)[:, :, np.newaxis]   # (H,W,1) float
            # Composite: camera person + drum background where no person
            person = frame.astype(np.float32)
            drum   = bg.astype(np.float32)
            # Lightly blend drum overlay onto the person area (OVERLAY_ALPHA)
            drum_on_person = cv2.addWeighted(drum, OVERLAY_ALPHA,
                                             person, 1 - OVERLAY_ALPHA, 0
                                             ).astype(np.float32)
            result = (drum_on_person * alpha + drum * (1.0 - alpha)).astype(np.uint8)
        elif show_camera:
            result = cv2.addWeighted(bg, OVERLAY_ALPHA,
                                     frame, 1 - OVERLAY_ALPHA, 0)
        else:
            # Camera off – show drum image only (slightly darkened)
            result = cv2.addWeighted(bg, 0.85,
                                     np.zeros_like(bg), 0.15, 0)

        # ── Drum zones ────────────────────────────────────────────────────────
        for name, zone_ref in DRUM_ZONES.items():
            cx, cy, rx, ry = self._scale_zone(zone_ref, w, h)
            flashing = now < self._flash_until.get(name, 0)
            color = FLASH_COLOR if flashing else ZONE_COLORS.get(name, (255, 255, 255))

            if flashing:
                layer = result.copy()
                cv2.ellipse(layer, (cx, cy), (rx, ry), 0, 0, 360, color, -1)
                cv2.addWeighted(layer, 0.5, result, 0.5, 0, result)

            if show_zones:
                cv2.ellipse(result, (cx, cy), (rx, ry), 0, 0, 360, color, 2)
                cv2.putText(result, name, (cx - rx, cy - ry - 4),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.38,
                            (220, 220, 220), 1, cv2.LINE_AA)

        # ── Pedal zones – dashed ellipses at the bottom of the frame ─────────
        for name, zone_ref in PEDAL_ZONES.items():
            cx, cy, rx, ry = self._scale_zone(zone_ref, w, h)
            flashing = now < self._flash_until.get(name, 0)
            color = FLASH_COLOR if flashing else PEDAL_COLORS.get(name, (0, 200, 200))

            if flashing:
                layer = result.copy()
                cv2.ellipse(layer, (cx, cy), (rx, ry), 0, 0, 360, color, -1)
                cv2.addWeighted(layer, 0.55, result, 0.45, 0, result)

            if show_zones:
                # Dashed ellipse – drawn as arc segments every 20°
                for ang in range(0, 360, 20):
                    cv2.ellipse(result, (cx, cy), (rx, ry), 0, ang, ang + 12, color, 2)
                label = ("bass [pedal]" if name == "bass_drum"
                         else name.replace("_pedal", " [pedal]"))
                cv2.putText(result, label, (cx - rx, cy - ry - 4),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.38, color, 1, cv2.LINE_AA)

        return result
