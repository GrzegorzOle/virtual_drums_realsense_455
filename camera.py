"""
camera.py – Camera abstraction: Intel RealSense D4xx / Webcam fallback
"""

import numpy as np
import cv2

try:
    import pyrealsense2 as rs
    _RS_AVAILABLE = True
except ImportError:
    _RS_AVAILABLE = False

from config import (RS_COLOR_W, RS_COLOR_H, RS_DEPTH_W, RS_DEPTH_H,
                    RS_FPS, DEPTH_CLAMP_MIN, DEPTH_CLAMP_MAX)


class RealSenseCamera:
    def __init__(self):
        if not _RS_AVAILABLE:
            raise RuntimeError("pyrealsense2 not available.")
        self.pipeline = rs.pipeline()
        cfg = rs.config()
        # Check connected devices
        ctx = rs.context()
        devices = ctx.query_devices()
        if len(devices) == 0:
            raise RuntimeError("No RealSense device connected.")
        print(f"[RealSense] Found: {devices[0].get_info(rs.camera_info.name)}")

        cfg.enable_stream(rs.stream.color, RS_COLOR_W, RS_COLOR_H,
                          rs.format.bgr8, RS_FPS)
        cfg.enable_stream(rs.stream.depth, RS_DEPTH_W, RS_DEPTH_H,
                          rs.format.z16, RS_FPS)
        try:
            profile = self.pipeline.start(cfg)
        except Exception:
            # Fallback – try without forcing resolution
            cfg2 = rs.config()
            cfg2.enable_stream(rs.stream.color)
            cfg2.enable_stream(rs.stream.depth)
            profile = self.pipeline.start(cfg2)
            print("[RealSense] Started with default resolution.")

        self._align = rs.align(rs.stream.color)
        depth_sensor = profile.get_device().first_depth_sensor()
        self.depth_scale = depth_sensor.get_depth_scale()
        print(f"[RealSense] depth_scale={self.depth_scale:.6f}")

    def read(self):
        frames = self.pipeline.wait_for_frames()
        aligned = self._align.process(frames)
        color_frame = aligned.get_color_frame()
        depth_frame = aligned.get_depth_frame()
        if not color_frame or not depth_frame:
            return None, None
        color_bgr = np.asanyarray(color_frame.get_data())
        depth_raw = np.asanyarray(depth_frame.get_data()).astype(np.float32)
        depth_m   = depth_raw * self.depth_scale
        depth_m[(depth_m < DEPTH_CLAMP_MIN) | (depth_m > DEPTH_CLAMP_MAX)] = 0.0
        return color_bgr, depth_m

    def get_depth_at(self, depth_m, x, y, patch=5):
        h, w = depth_m.shape
        x0, x1 = max(0, x - patch), min(w, x + patch)
        y0, y1 = max(0, y - patch), min(h, y + patch)
        region = depth_m[y0:y1, x0:x1]
        valid  = region[region > 0]
        return float(valid.mean()) if valid.size else 0.0

    def release(self):
        self.pipeline.stop()


class WebcamCamera:
    def __init__(self, index: int = 0):
        self.cap = cv2.VideoCapture(index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  RS_COLOR_W)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, RS_COLOR_H)
        self.cap.set(cv2.CAP_PROP_FPS, RS_FPS)
        actual_w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        print(f"[Webcam] Resolution: {actual_w}x{actual_h}")

    def read(self):
        ret, frame = self.cap.read()
        if not ret:
            return None, None
        return frame, None

    def get_depth_at(self, depth_m, x, y, patch=5):
        return 0.0

    def release(self):
        self.cap.release()


def create_camera():
    if _RS_AVAILABLE:
        try:
            return RealSenseCamera()
        except Exception as e:
            print(f"[camera] RealSense error: {e} – falling back to Webcam")
    return WebcamCamera()
