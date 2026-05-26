"""MediaPipe Pose Landmarker integration (Tasks API, VIDEO running mode).

The lite model bundle (~7 MB) is downloaded automatically on first run.
"""
from __future__ import annotations

import time
import urllib.request
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional

import numpy as np

import mediapipe as mp
from mediapipe.tasks import python as _mp_python
from mediapipe.tasks.python import vision as _mp_vision

# --------------------------------------------------------------------------- #
# Model                                                                        #
# --------------------------------------------------------------------------- #

_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "pose_landmarker/pose_landmarker_lite/float16/latest/"
    "pose_landmarker_lite.task"
)
_DEFAULT_MODEL_PATH = Path(__file__).parent.parent / "pose_landmarker_lite.task"

# --------------------------------------------------------------------------- #
# Landmark indices we care about                                               #
# --------------------------------------------------------------------------- #

#: Maps a human-friendly name to a MediaPipe pose landmark index.
TRACKED_LANDMARKS: Dict[str, int] = {
    "left_wrist": 15,
    "right_wrist": 16,
    "left_ankle": 27,
    "right_ankle": 28,
}


class LandmarkPoint(NamedTuple):
    """A single tracked body point in normalised screen coordinates."""

    name: str
    x: float          # horizontal position, [0, 1]
    y: float          # vertical position, [0, 1]
    visibility: float  # confidence in [0, 1] that the point is visible


# --------------------------------------------------------------------------- #
# Model download helper                                                        #
# --------------------------------------------------------------------------- #

def ensure_model(model_path: Path = _DEFAULT_MODEL_PATH) -> Path:
    """Download the Pose Landmarker model bundle if it is not already present.

    Args:
        model_path: Destination file path for the ``.task`` bundle.

    Returns:
        The resolved path to the model file.

    Raises:
        RuntimeError: If the download fails and the file does not exist.
    """
    if model_path.exists():
        return model_path

    print(f"[virtual_drums] Downloading Pose Landmarker model → {model_path}")
    model_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        urllib.request.urlretrieve(_MODEL_URL, model_path)
    except Exception as exc:
        raise RuntimeError(
            f"Failed to download pose landmarker model from {_MODEL_URL!r}.\n"
            "Please download it manually and place it at:\n"
            f"  {model_path}\n"
            f"Original error: {exc}"
        ) from exc

    print("[virtual_drums] Model download complete.")
    return model_path


# --------------------------------------------------------------------------- #
# Tracker                                                                      #
# --------------------------------------------------------------------------- #

class PoseTracker:
    """Wraps MediaPipe Pose Landmarker for per-video-frame pose estimation.

    Example::

        tracker = PoseTracker()
        points = tracker.process(rgb_frame)
        for pt in points:
            print(pt.name, pt.x, pt.y)
        tracker.close()
    """

    def __init__(self, model_path: Optional[Path] = None) -> None:
        if model_path is None:
            model_path = ensure_model()

        base_options = _mp_python.BaseOptions(
            model_asset_path=str(model_path)
        )
        options = _mp_vision.PoseLandmarkerOptions(
            base_options=base_options,
            running_mode=_mp_vision.RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._landmarker = _mp_vision.PoseLandmarker.create_from_options(options)
        self._start_time_ms = int(time.monotonic() * 1_000)

    def process(self, rgb_frame: np.ndarray) -> List[LandmarkPoint]:
        """Detect pose landmarks in *rgb_frame* and return tracked points.

        Args:
            rgb_frame: An HxWx3 uint8 array in **RGB** colour order.

        Returns:
            A list of :class:`LandmarkPoint` for each tracked body part
            (wrists and ankles).  Returns an empty list when no person is
            detected.
        """
        timestamp_ms = int(time.monotonic() * 1_000) - self._start_time_ms

        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        result = self._landmarker.detect_for_video(mp_image, timestamp_ms)

        if not result.pose_landmarks:
            return []

        landmarks = result.pose_landmarks[0]  # first detected person
        points: List[LandmarkPoint] = []

        for name, idx in TRACKED_LANDMARKS.items():
            lm = landmarks[idx]
            points.append(LandmarkPoint(
                name=name,
                x=max(0.0, min(1.0, lm.x)),
                y=max(0.0, min(1.0, lm.y)),
                visibility=lm.visibility if lm.visibility is not None else 0.0,
            ))

        return points

    def close(self) -> None:
        """Release the underlying MediaPipe landmarker resources."""
        self._landmarker.close()
