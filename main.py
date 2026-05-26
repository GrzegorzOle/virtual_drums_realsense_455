"""Entry point for Virtual Drums."""
from virtual_drums.app import VirtualDrumsApp


def main() -> None:
    """Create and start the Virtual Drums application."""
    app = VirtualDrumsApp()
    app.run()
"""
main.py – Virtual Drums main loop
Run:  python main.py
Quit: press Q
"""

import cv2
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

# Fedora / Wayland: force X11 (xcb) backend for OpenCV Qt windows
# unless the user has already set QT_QPA_PLATFORM.
if "QT_QPA_PLATFORM" not in os.environ:
    os.environ["QT_QPA_PLATFORM"] = "xcb"

from camera       import create_camera
from pose_tracker import PoseTracker
from hit_detector import HitDetector
from drum_engine  import DrumEngine
from overlay      import DrumOverlay

DRUM_IMG = os.path.join(os.path.dirname(__file__), "drums.jpg")


def main():
    start_fullscreen = "--fullscreen" in sys.argv or "-f" in sys.argv
    show_camera      = "--no-camera"  not in sys.argv
    show_zones       = "--no-zones"   not in sys.argv
    bg_remove        = "--bg-remove"  in sys.argv

    camera   = create_camera()
    tracker  = PoseTracker()
    detector = HitDetector()
    engine   = DrumEngine()
    overlay  = DrumOverlay(DRUM_IMG)

    # Check whether an OpenCV GUI window can be opened
    gui_ok = False
    fullscreen = False
    try:
        cv2.namedWindow("Virtual Drums", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("Virtual Drums", 1280, 720)
        if start_fullscreen:
            cv2.setWindowProperty("Virtual Drums",
                                  cv2.WND_PROP_FULLSCREEN,
                                  cv2.WINDOW_FULLSCREEN)
            fullscreen = True
        gui_ok = True
    except cv2.error as e:
        print(f"[main] No OpenCV GUI: {e}")
        print("[main] Install: pip install opencv-contrib-python  (NOT headless)")
        print("[main] or:      sudo dnf install python3-opencv")
        print("[main] Continuing without preview – audio still active.")

    debug = False
    print("[main] Ready – Q: quit | D: debug | F: fullscreen | C: camera | Z: zones | B: bg remove")

    while True:
        color_bgr, depth_m = camera.read()
        if color_bgr is None:
            continue

        state = tracker.process(color_bgr, depth_m, camera)

        hits = []
        if state:
            hits = detector.update(state)
            if hits:
                engine.play_many(hits)
                overlay.trigger_flash(hits)
                print(f"[HIT] {', '.join(hits)}")

        if gui_ok:
            seg = state.seg_mask if (state and bg_remove) else None
            frame = overlay.draw(color_bgr, show_camera=show_camera,
                                 show_zones=show_zones, seg_mask=seg)
            if debug and state:
                tracker.draw_landmarks(frame, state)

            hit_txt  = ", ".join(hits) if hits else ""
            cv2.putText(frame, f"HIT: {hit_txt}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 100), 2)

            cam_icon   = "[CAM ON]"    if show_camera else "[CAM OFF]"
            zones_icon = "[ZONES ON]"  if show_zones  else "[ZONES OFF]"
            bg_icon    = "[BG OFF]"    if bg_remove   else "[BG ON]"
            hint = (f"[Q] quit  [D] debug  [F] fullscreen"
                    f"  [C] {cam_icon}  [Z] {zones_icon}  [B] {bg_icon}")
            cv2.putText(frame, hint, (10, frame.shape[0] - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 180, 180), 1)

            cv2.imshow("Virtual Drums", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('d'):
                debug = not debug
            elif key == ord('c'):
                show_camera = not show_camera
                print(f"[main] Camera: {'ON' if show_camera else 'OFF'}")
            elif key == ord('z'):
                show_zones = not show_zones
                print(f"[main] Zones: {'ON' if show_zones else 'OFF'}")
            elif key == ord('b'):
                bg_remove = not bg_remove
                print(f"[main] Background removal: {'ON' if bg_remove else 'OFF'}")
            elif key == ord('f'):
                fullscreen = not fullscreen
                if fullscreen:
                    cv2.setWindowProperty("Virtual Drums",
                                          cv2.WND_PROP_FULLSCREEN,
                                          cv2.WINDOW_FULLSCREEN)
                else:
                    cv2.setWindowProperty("Virtual Drums",
                                          cv2.WND_PROP_FULLSCREEN,
                                          cv2.WINDOW_NORMAL)
                    cv2.resizeWindow("Virtual Drums", 1280, 720)
        else:
            # No GUI – exit only via Ctrl+C
            pass

    camera.release()
    tracker.close()
    engine.shutdown()
    if gui_ok:
        cv2.destroyAllWindows()
    print("[main] Closed.")


if __name__ == "__main__":
    main()
