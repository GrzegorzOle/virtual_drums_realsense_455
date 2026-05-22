"""Main application loop for Virtual Drums."""
from __future__ import annotations

import time
from typing import Optional

import cv2
import pygame

from .camera import RealSenseCamera
from .drum_kit import DrumZone, HitDetector, default_zones
from .pose_tracker import PoseTracker
from .sound_engine import create_sounds, init_mixer
from .visualizer import draw_hud, draw_landmarks, draw_zones


class VirtualDrumsApp:
    """Orchestrates camera capture, pose tracking, hit detection, and display.

    Typical usage::

        app = VirtualDrumsApp()
        app.run()
    """

    # How long (seconds) to keep a zone highlighted after a hit
    _HIT_FLASH_DURATION: float = 0.12

    def __init__(self) -> None:
        init_mixer()
        self.sounds = create_sounds()
        self.zones = default_zones()
        self.detector = HitDetector(self.zones)
        self.camera = RealSenseCamera()
        self.tracker = PoseTracker()
        self._active_zone: Optional[DrumZone] = None
        self._active_landmark: Optional[str] = None
        self._hit_time: float = 0.0

    def run(self) -> None:
        """Start the main loop.  Press **q** in the OpenCV window to exit."""
        try:
            while True:
                bgr = self.camera.read()
                if bgr is None:
                    continue

                # Mirror the frame so movements feel natural
                bgr = cv2.flip(bgr, 1)

                # Pose estimation expects an RGB image
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                points = self.tracker.process(rgb)

                # Clear hit highlight once flash duration has passed
                now = time.monotonic()
                if now - self._hit_time > self._HIT_FLASH_DURATION:
                    self._active_zone = None
                    self._active_landmark = None

                # Check every tracked landmark for drum hits
                for pt in points:
                    # Mirror x coordinate to match the flipped frame
                    mirrored_x = 1.0 - pt.x
                    hit_zone = self.detector.update(
                        pt.name, mirrored_x, pt.y, self.sounds
                    )
                    if hit_zone is not None:
                        self._active_zone = hit_zone
                        self._active_landmark = pt.name
                        self._hit_time = now

                # Visualise (use mirrored x for drawing too)
                mirrored_points = [
                    pt._replace(x=1.0 - pt.x) for pt in points
                ]
                draw_zones(bgr, self.zones, self._active_zone)
                draw_landmarks(
                    bgr,
                    mirrored_points,
                    self._active_zone,
                    self._active_landmark,
                )
                draw_hud(bgr)

                cv2.imshow("Virtual Drums", bgr)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

        finally:
            self._cleanup()

    def _cleanup(self) -> None:
        """Release all held resources."""
        self.tracker.close()
        self.camera.stop()
        cv2.destroyAllWindows()
        pygame.mixer.quit()
