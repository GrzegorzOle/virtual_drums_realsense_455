"""Intel RealSense D455 colour-stream interface."""
from __future__ import annotations

import numpy as np
import pyrealsense2 as rs


class RealSenseCamera:
    """Manages the RealSense D455 colour pipeline.

    Usage::

        with RealSenseCamera() as cam:
            while True:
                frame = cam.read()
                if frame is not None:
                    process(frame)
    """

    def __init__(
        self,
        width: int = 848,
        height: int = 480,
        fps: int = 30,
    ) -> None:
        self._pipeline = rs.pipeline()
        config = rs.config()
        config.enable_stream(
            rs.stream.color, width, height, rs.format.bgr8, fps
        )
        self._pipeline.start(config)

    def read(self) -> "np.ndarray | None":
        """Block until the next frame arrives and return it as a BGR array.

        Returns ``None`` when no colour frame is available in the composite
        frameset (should be rare in normal operation).
        """
        frames = self._pipeline.wait_for_frames()
        colour_frame = frames.get_color_frame()
        if not colour_frame:
            return None
        return np.asanyarray(colour_frame.get_data())

    def stop(self) -> None:
        """Stop the RealSense pipeline and release hardware resources."""
        self._pipeline.stop()

    # ------------------------------------------------------------------ #
    # Context-manager support                                              #
    # ------------------------------------------------------------------ #

    def __enter__(self) -> RealSenseCamera:
        return self

    def __exit__(self, *_: object) -> None:
        self.stop()
