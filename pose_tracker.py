"""
pose_tracker.py – MediaPipe Pose Landmarker (Tasks API >= 0.10)
Model is downloaded automatically on first run.
"""

import os
import urllib.request
import cv2
import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Dict, Tuple

import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
from mediapipe.tasks.python.components.containers.landmark import NormalizedLandmark

from config import (MP_MODEL_COMPLEXITY, MP_MIN_DETECTION_CONF,
                    MP_MIN_TRACKING_CONF, STREAM_W, STREAM_H)

# ─── Model path ───────────────────────────────────────────────────────────────
_MODEL_DIR  = os.path.join(os.path.dirname(__file__), "models")
_MODEL_FILE = os.path.join(_MODEL_DIR, "pose_landmarker_full.task")
_MODEL_URL  = ("https://storage.googleapis.com/mediapipe-models/"
               "pose_landmarker/pose_landmarker_full/float16/latest/"
               "pose_landmarker_full.task")

# MediaPipe Pose landmark indices (33 total)
IDX_SHOULDER_L = 11
IDX_SHOULDER_R = 12
IDX_ELBOW_L    = 13
IDX_ELBOW_R    = 14
IDX_WRIST_L    = 15
IDX_WRIST_R    = 16
IDX_HIP_L      = 23
IDX_HIP_R      = 24
IDX_KNEE_L     = 25
IDX_KNEE_R     = 26
IDX_ANKLE_L    = 27
IDX_ANKLE_R    = 28

# Bone pairs for skeleton rendering
SKELETON_BONES = [
    (IDX_SHOULDER_L, IDX_SHOULDER_R),  # shoulders
    (IDX_SHOULDER_L, IDX_ELBOW_L),
    (IDX_ELBOW_L,    IDX_WRIST_L),
    (IDX_SHOULDER_R, IDX_ELBOW_R),
    (IDX_ELBOW_R,    IDX_WRIST_R),
    (IDX_SHOULDER_L, IDX_HIP_L),
    (IDX_SHOULDER_R, IDX_HIP_R),
    (IDX_HIP_L,      IDX_HIP_R),       # hips
    (IDX_HIP_L,      IDX_KNEE_L),
    (IDX_KNEE_L,     IDX_ANKLE_L),
    (IDX_HIP_R,      IDX_KNEE_R),
    (IDX_KNEE_R,     IDX_ANKLE_R),
]


def _ensure_model():
    os.makedirs(_MODEL_DIR, exist_ok=True)
    if not os.path.exists(_MODEL_FILE):
        print(f"[PoseTracker] Downloading model (~30 MB)…")
        urllib.request.urlretrieve(_MODEL_URL, _MODEL_FILE)
        print("[PoseTracker] Model downloaded.")


@dataclass
class BodyState:
    wrist_l:    Tuple[int, int] = (0, 0)
    wrist_r:    Tuple[int, int] = (0, 0)
    ankle_l:    Tuple[int, int] = (0, 0)
    ankle_r:    Tuple[int, int] = (0, 0)
    # Full skeleton points (index -> (x, y)) in STREAM_W×STREAM_H space
    skeleton:   Dict[int, Tuple[int, int]] = field(default_factory=dict)
    vis:        Dict[str, float] = field(default_factory=dict)
    depth:      Dict[str, float] = field(default_factory=dict)
    # Person segmentation mask (float32, 0=background, 1=person) or None
    seg_mask:   Optional[np.ndarray] = None


class PoseTracker:
    def __init__(self):
        _ensure_model()
        base_opts = mp_python.BaseOptions(model_asset_path=_MODEL_FILE)
        options = mp_vision.PoseLandmarkerOptions(
            base_options=base_opts,
            running_mode=mp_vision.RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=MP_MIN_DETECTION_CONF,
            min_tracking_confidence=MP_MIN_TRACKING_CONF,
            min_pose_presence_confidence=0.5,
            output_segmentation_masks=True,   # enable background removal mask
        )
        self._landmarker = mp_vision.PoseLandmarker.create_from_options(options)
        self._frame_ts = 0   # timestamp in ms

    def process(self, bgr_frame: np.ndarray,
                depth_m: Optional[np.ndarray],
                camera) -> Optional[BodyState]:
        h, w = bgr_frame.shape[:2]
        rgb = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
        mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        self._frame_ts += 33   # ~30 fps
        result = self._landmarker.detect_for_video(mp_img, self._frame_ts)

        if not result.pose_landmarks or len(result.pose_landmarks) == 0:
            return None

        lm: list[NormalizedLandmark] = result.pose_landmarks[0]

        # IMPORTANT: always normalize to STREAM_W×STREAM_H reference space
        # (1280×720) regardless of actual camera resolution (e.g. Webcam 640×480).
        # This ensures hit_detector and overlay always use the same coordinate
        # space as DRUM_ZONES / PEDAL_ZONES defined in config.py.
        def px(idx) -> Tuple[int, int]:
            pt = lm[idx]
            return int(pt.x * STREAM_W), int(pt.y * STREAM_H)

        def vis(idx) -> float:
            return float(getattr(lm[idx], 'visibility', 1.0))

        wl, wr = px(IDX_WRIST_L), px(IDX_WRIST_R)
        al, ar = px(IDX_ANKLE_L), px(IDX_ANKLE_R)

        # Collect all points needed for skeleton rendering
        all_idx = set()
        for a, b in SKELETON_BONES:
            all_idx.add(a)
            all_idx.add(b)
        skeleton = {idx: px(idx) for idx in all_idx}

        state = BodyState(
            wrist_l=wl, wrist_r=wr,
            ankle_l=al, ankle_r=ar,
            skeleton=skeleton,
            vis={
                "wrist_l": vis(IDX_WRIST_L),
                "wrist_r": vis(IDX_WRIST_R),
                "ankle_l": vis(IDX_ANKLE_L),
                "ankle_r": vis(IDX_ANKLE_R),
            }
        )

        # Extract segmentation mask (float32, 0=background, 1=person)
        if result.segmentation_masks:
            raw = result.segmentation_masks[0].numpy_view()   # (H_model, W_model)
            # Scale to reference resolution 1280×720
            mask = cv2.resize(raw, (STREAM_W, STREAM_H),
                              interpolation=cv2.INTER_LINEAR)
            # Soften edges slightly
            mask = cv2.GaussianBlur(mask, (15, 15), 0)
            state.seg_mask = mask

        if depth_m is not None:
            # depth_m is in camera space – scale coordinates back
            sx, sy = w / STREAM_W, h / STREAM_H
            for key, (rx, ry) in [("wrist_l", wl), ("wrist_r", wr),
                                   ("ankle_l", al), ("ankle_r", ar)]:
                state.depth[key] = camera.get_depth_at(
                    depth_m, int(rx * sx), int(ry * sy))

        return state

    def draw_landmarks(self, frame: np.ndarray, state: BodyState) -> None:
        """Draw skeleton on frame. Positions in state are in 1280×720 space –
        scaled to actual frame size before drawing."""
        fh, fw = frame.shape[:2]
        sx = fw / STREAM_W
        sy = fh / STREAM_H

        def sp(pt: Tuple[int, int]) -> Tuple[int, int]:
            return (int(pt[0] * sx), int(pt[1] * sy))

        sk = {idx: sp(pt) for idx, pt in state.skeleton.items()}

        # Bone lines
        for idx_a, idx_b in SKELETON_BONES:
            if idx_a in sk and idx_b in sk:
                cv2.line(frame, sk[idx_a], sk[idx_b], (180, 180, 180), 2, cv2.LINE_AA)

        # Joint circles
        for idx, pt in sk.items():
            cv2.circle(frame, pt, 5, (200, 200, 200), -1)

        # Wrists and ankles – highlighted with colour + label
        for label, raw_pt, color in [
            ("WL", state.wrist_l, (0, 220, 255)),
            ("WR", state.wrist_r, (0, 220, 255)),
            ("AL", state.ankle_l, (255, 180,  50)),
            ("AR", state.ankle_r, (255, 180,  50)),
        ]:
            pt = sp(raw_pt)
            cv2.circle(frame, pt, 10, color, -1)
            cv2.circle(frame, pt, 10, (255, 255, 255), 1)
            cv2.putText(frame, label, (pt[0] + 10, pt[1] - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    def close(self):
        self._landmarker.close()
