# Virtual Drums — RealSense D455

A real-time computer vision project that turns an **Intel RealSense D455** camera into a virtual drum kit.

## How it works

1. A colour stream from the **RealSense D455** is captured at 848 × 480 px / 30 fps.
2. **MediaPipe Pose Landmarker** (Tasks API, *lite* model) tracks 33 body landmarks on every frame.
3. The positions of both **wrists** (landmarks 15 & 16) and both **ankles** (landmarks 27 & 28) are extracted.
4. Predefined drum zones are drawn as semi-transparent rectangles on the camera feed.
5. Whenever a tracked point moves **downward** into a zone with sufficient velocity, the corresponding drum sound is synthesised and played immediately.

The display is horizontally flipped (mirror mode) so movements feel natural for the performer.

## Drum layout

```
+----------+--------+----------+
|  Hi-Hat  | Snare  |  Crash   |
+----------+--------+----------+
|       Bass L      |  Bass R  |
+-------------------+----------+
```

| Zone   | Screen region              | Sound   |
|--------|----------------------------|---------|
| Hi-Hat | Left, middle height        | Hi-hat  |
| Snare  | Centre, middle height      | Snare   |
| Crash  | Right, upper               | Crash   |
| Bass L | Lower-left                 | Kick    |
| Bass R | Lower-right                | Kick    |

Any of the four tracked points (wrists + ankles) can trigger any zone they enter.

## Requirements

- **Python 3.9+**
- **Intel RealSense D455** with the [RealSense SDK 2.0](https://github.com/IntelRealSense/librealsense/releases) installed
- A display capable of showing an OpenCV window

## Installation

```bash
pip install -r requirements.txt
```

The MediaPipe Pose Landmarker model bundle (~7 MB) is downloaded automatically on the **first run**.

## Usage

```bash
python main.py
```

Press **`q`** in the video window to quit.

## Project structure

```
virtual_drums/
  __init__.py      – package marker
  camera.py        – RealSense D455 colour-stream interface
  pose_tracker.py  – MediaPipe Pose Landmarker wrapper (Tasks API, VIDEO mode)
  drum_kit.py      – DrumZone dataclass and downward-velocity HitDetector
  sound_engine.py  – NumPy-synthesised drum sounds via pygame
  visualizer.py    – OpenCV semi-transparent zone overlay and landmark drawing
  app.py           – main application loop
main.py            – entry-point script
requirements.txt   – Python dependencies
```

## Sounds

All drum sounds are generated programmatically using NumPy — no external audio files are required:

| Key       | Description                                   |
|-----------|-----------------------------------------------|
| `kick`    | Low sine with pitch-drop sweep, fast decay    |
| `snare`   | Pitched tone + broadband noise, medium decay  |
| `hihat`   | Broadband noise, very fast decay              |
| `crash`   | Broadband noise + shimmer, slow decay         |
| `tom_hi`  | 200 Hz sine, medium decay                     |
| `tom_lo`  | 100 Hz sine, medium decay                     |
# Virtual Drums

A real-time air-drumming system using a camera, [MediaPipe](https://developers.google.com/mediapipe) pose estimation, and [pygame-ce](https://pyga.me/) audio playback. Play drums by moving your wrists over virtual drum zones and pressing foot pedals with your ankles — no physical drum kit required.

---

## Features

- **Real-time body tracking** via MediaPipe PoseLandmarker (Tasks API)
- **Intel RealSense D4xx** depth camera support with automatic webcam fallback
- **Two hit detection modes:**
  - Wrists → zone-entry detection (wrist enters an ellipse from above)
  - Ankles → velocity detection inside persistent pedal zones
- **Background removal** mode using MediaPipe segmentation masks
- **Dynamic overlay** with drum kit image, colour-coded zone ellipses, and hit flash effects
- **Skeleton debug view** showing all tracked joints on screen
- **Auto-download** of the MediaPipe pose model on first run (~30 MB)
- **Sound backend auto-detection:** pygame-ce (preferred) or sounddevice fallback

![Virtual Drums](drums.jpg)

---

## Project structure

```
virtual_drums/
├── main.py                 # Main loop – orchestrates all modules
├── config.py               # All configuration constants (zones, thresholds, …)
├── camera.py               # Camera abstraction: RealSense or webcam fallback
├── pose_tracker.py         # MediaPipe PoseLandmarker → BodyState dataclass
├── hit_detector.py         # Hit detection for wrists (entry) and ankles (velocity)
├── drum_engine.py          # Sound engine: pygame-ce or sounddevice fallback
├── overlay.py              # Graphic overlay, zone ellipses, flash effects
├── _calibrate_zones.py     # Interactive utility for calibrating drum zone positions
├── models/
│   └── pose_landmarker_full.task   # MediaPipe model (auto-downloaded, ~30 MB)
├── sounds/
│   ├── bass_drum.wav
│   ├── snare.wav
│   ├── hi_hat.wav
│   ├── tom_hi.wav
│   ├── tom_mid.wav
│   ├── tom_floor.wav
│   ├── crash.wav
│   └── ride.wav
└── drums.jpg               # Drum kit reference image used as the overlay
```

---

## Requirements

| Package | Version | Notes |
|---|---|---|
| Python | ≥ 3.11 | Tested on 3.14 |
| `pyrealsense2` | ≥ 2.55 | Optional – webcam fallback if absent |
| `mediapipe` | ≥ 0.10 | Tasks API required |
| `opencv-contrib-python` | ≥ 4.10 | **Not** headless; GUI required |
| `numpy` | ≥ 1.26 | |
| `pygame-ce` | ≥ 2.4 | Preferred audio backend |
| `sounddevice` + `soundfile` | ≥ 0.5 / 0.13 | Alternative audio backend |

Install all dependencies:
```bash
pip install pyrealsense2 mediapipe opencv-contrib-python pygame-ce numpy
```

> **Note:** Install **only one** OpenCV package. `opencv-contrib-python` and `opencv-python` conflict — installing both breaks `cv2.imread`.

---

## Quick start

```bash
cd ~/PycharmProjects/virtual_drums
source .venv/bin/activate

# First run downloads the MediaPipe model (~30 MB)
python main.py
```

### Command-line options

| Flag | Description |
|---|---|
| `--fullscreen` / `-f` | Start in fullscreen mode |
| `--no-camera` | Hide the camera feed (show drum image only) |
| `--no-zones` | Hide zone ellipses |
| `--bg-remove` | Enable background removal (person on drum-kit background) |

### Runtime keyboard shortcuts

| Key | Action |
|---|---|
| `Q` | Quit |
| `D` | Toggle debug skeleton overlay |
| `F` | Toggle fullscreen |
| `C` | Toggle camera feed visibility |
| `Z` | Toggle zone ellipses visibility |
| `B` | Toggle background removal |

---

## Data flow (one frame)

```
RealSense / Webcam
    │
    ▼  color_bgr, depth_m
PoseTracker.process()
    │
    ▼  BodyState { wrist_l, wrist_r, ankle_l, ankle_r, skeleton, vis, depth, seg_mask }
HitDetector.update()
    │
    ▼  hits: list[str]  ← names of triggered zones
DrumEngine.play_many(hits)     DrumOverlay.trigger_flash(hits)
    │                                     │
    ▼  audio playback              ▼  zone flash effect
                          DrumOverlay.draw(color_bgr)
                                    │
                                    ▼  cv2.imshow()
```

---

## Module reference

### `config.py`

Central configuration file. **All tuning should be done here only.**

#### General settings

| Constant | Default | Description |
|---|---|---|
| `STREAM_W` / `STREAM_H` | 1280 / 720 | Reference coordinate space for all zones |
| `OVERLAY_ALPHA` | 0.45 | Drum image blend ratio over the camera frame |
| `HIT_FLASH_MS` | 80 ms | Zone highlight duration after a hit |

#### Hit detection thresholds

| Constant | Default | Description |
|---|---|---|
| `HAND_ENTRY_THRESHOLD` | 4 px/frame | Min downward speed for a wrist entering a drum zone |
| `FOOT_VELOCITY_THRESHOLD` | 4 px/frame | Min downward ankle speed inside a pedal zone |
| `HIT_COOLDOWN_MS` | 180 ms | Per-zone lockout after a hit (anti-bounce) |

#### MediaPipe settings

| Constant | Default | Description |
|---|---|---|
| `MP_MODEL_COMPLEXITY` | 1 | 0 = fast, 1 = balanced, 2 = accurate |
| `MP_SMOOTH_LANDMARKS` | True | Temporal smoothing of landmarks |
| `MP_MIN_DETECTION_CONF` | 0.6 | Minimum pose detection confidence |
| `MP_MIN_TRACKING_CONF` | 0.5 | Minimum pose tracking confidence |

#### RealSense settings

| Constant | Default | Description |
|---|---|---|
| `RS_COLOR_W/H` | 1280 / 720 | Color stream resolution |
| `RS_DEPTH_W/H` | 1280 / 720 | Depth stream resolution |
| `RS_FPS` | 30 | Stream frame rate |
| `DEPTH_CLAMP_MIN/MAX` | 0.3 / 3.0 m | Depth range; values outside are zeroed |

#### Drum zones (`DRUM_ZONES`)

Elliptical hit zones for wrists. Format: `(center_x, center_y, radius_x, radius_y)` at 1280×720.

```python
DRUM_ZONES = {
    "hi_hat":      (1007, 133,  85, 28),
    "crash_left":  ( 964, 218,  75, 25),
    "ride":        ( 283, 132,  90, 28),
    "crash_right": ( 234, 226,  70, 24),
    "tom_hi":      ( 883, 314,  70, 52),
    "tom_mid":     ( 354, 313,  70, 52),
    "snare":       ( 753, 266,  82, 58),
    "tom_floor":   ( 522, 281,  85, 58),
    "bass_drum":   ( 587, 432, 125, 88),
}
```

#### Pedal zones (`PEDAL_ZONES`)

Large ellipses near the bottom of the frame for foot detection. Feet may rest inside these zones — hits are triggered by downward velocity, not zone entry.

```python
PEDAL_ZONES = {
    "bass_drum":    (430, 620, 180, 80),   # right foot (left side of unmirrored frame)
    "hi_hat_pedal": (850, 620, 180, 80),   # left foot  (right side of unmirrored frame)
}
```

#### Sound mappings

```python
DRUM_SOUNDS = {
    "hi_hat":      "sounds/hi_hat.wav",
    "crash_left":  "sounds/crash.wav",
    "ride":        "sounds/ride.wav",
    "crash_right": "sounds/crash.wav",
    "tom_hi":      "sounds/tom_hi.wav",
    "tom_mid":     "sounds/tom_mid.wav",
    "snare":       "sounds/snare.wav",
    "tom_floor":   "sounds/tom_floor.wav",
    "bass_drum":   "sounds/bass_drum.wav",
}

PEDAL_SOUNDS = {
    "bass_drum":    "sounds/bass_drum.wav",
    "hi_hat_pedal": "sounds/hi_hat.wav",
}
```

---

### `camera.py`

Classes: `RealSenseCamera`, `WebcamCamera`, factory function `create_camera()`.

**Factory logic:**
1. If `pyrealsense2` is installed → try `RealSenseCamera`
2. On any RealSense error → fall back to `WebcamCamera`

**Public interface (both classes):**

| Method | Returns | Description |
|---|---|---|
| `read()` | `(color_bgr, depth_m)` | Returns BGR frame and depth map in metres (depth is `None` for webcam) |
| `get_depth_at(depth_m, x, y, patch=5)` | `float` | Mean depth [m] in a patch window around (x, y) |
| `release()` | — | Stops the camera pipeline |

`RealSenseCamera` first attempts `1280×720 @ 30 fps`. On failure it retries with the device's default resolution.

---

### `pose_tracker.py`

Class: `PoseTracker` | Dataclass: `BodyState`

Uses **MediaPipe Tasks API** (`PoseLandmarker`) in `VIDEO` mode. The model file `pose_landmarker_full.task` is downloaded automatically from `storage.googleapis.com` on first run.

All landmark coordinates are normalised to **1280×720 reference space** regardless of the actual camera resolution, so they always match `DRUM_ZONES` / `PEDAL_ZONES` defined in `config.py`.

#### `BodyState` fields

| Field | Type | Description |
|---|---|---|
| `wrist_l` / `wrist_r` | `(int, int)` | Wrist pixel position in 1280×720 space |
| `ankle_l` / `ankle_r` | `(int, int)` | Ankle pixel position in 1280×720 space |
| `skeleton` | `Dict[int, (int,int)]` | All skeleton joint positions for rendering |
| `vis` | `Dict[str, float]` | Landmark visibility scores (0–1) |
| `depth` | `Dict[str, float]` | Depth [m] from RealSense (0 = unavailable) |
| `seg_mask` | `np.ndarray \| None` | Float32 person segmentation mask (0=background, 1=person) |

#### MediaPipe landmark indices used

| Body point | Index |
|---|---|
| LEFT_SHOULDER | 11 |
| RIGHT_SHOULDER | 12 |
| LEFT_ELBOW | 13 |
| RIGHT_ELBOW | 14 |
| LEFT_WRIST | 15 |
| RIGHT_WRIST | 16 |
| LEFT_HIP | 23 |
| RIGHT_HIP | 24 |
| LEFT_KNEE | 25 |
| RIGHT_KNEE | 26 |
| LEFT_ANKLE | 27 |
| RIGHT_ANKLE | 28 |

#### Public methods

| Method | Description |
|---|---|
| `process(bgr_frame, depth_m, camera)` | Run pose estimation, return `BodyState` or `None` |
| `draw_landmarks(frame, state)` | Draw skeleton and highlighted wrist/ankle joints on frame |
| `close()` | Release MediaPipe resources |

---

### `hit_detector.py`

Class: `HitDetector`

#### Wrist detection (zone entry)

A hit is registered when a wrist **enters** a drum zone ellipse while moving downward:

1. Compute `dy = current_y − prev_y` for each wrist
2. Determine which zones the wrist is currently inside
3. For each zone that is **newly entered** (not occupied in the previous frame): if `dy ≥ HAND_ENTRY_THRESHOLD` → register hit
4. Apply per-zone cooldown (`HIT_COOLDOWN_MS`) to prevent double triggers

This avoids false positives when a wrist rests inside a zone.

#### Ankle/pedal detection (velocity inside zone)

A hit is registered when an ankle is **inside** a pedal zone and moves downward:

1. Compute `dy = current_y − prev_y` for each ankle
2. If `dy < FOOT_VELOCITY_THRESHOLD` → skip
3. For each `PEDAL_ZONE` the ankle is inside → register hit with cooldown

**Public method:**

| Method | Returns | Description |
|---|---|---|
| `update(state: BodyState)` | `list[str]` | All zone names hit in the current frame |

---

### `drum_engine.py`

Class: `DrumEngine`

Auto-detects the audio backend at import time:
- **pygame-ce** — preferred; ~5 ms latency, 16 polyphony channels
- **sounddevice + soundfile** — fallback; plays in daemon threads

Loads all sounds from `DRUM_SOUNDS` and `PEDAL_SOUNDS` at startup.

| Method | Description |
|---|---|
| `play(zone_name)` | Play the sound for a single zone |
| `play_many(zones)` | Play sounds for multiple zones simultaneously |
| `shutdown()` | Release audio resources |

---

### `overlay.py`

Class: `DrumOverlay`

Composites the drum kit image over the camera frame and draws interactive zone indicators.

**Rendering modes (controlled by `draw()` parameters):**

| `show_camera` | `seg_mask` | Result |
|---|---|---|
| `True` | `None` | Alpha-blend drum image over camera feed (`OVERLAY_ALPHA`) |
| `True` | mask provided | Background removal: person composited on top of drum image |
| `False` | any | Drum image only (slightly darkened) |

**Visual elements:**
- `DRUM_ZONES` — solid ellipse outlines with zone-specific colours
- `PEDAL_ZONES` — dashed ellipse outlines (drawn as arc segments every 20°)
- Hit flash — filled ellipse blended for `HIT_FLASH_MS` milliseconds after a hit
- Zone labels — rendered above each ellipse

All zones scale automatically from the 1280×720 reference resolution to the actual frame size.

| Method | Description |
|---|---|
| `trigger_flash(zone_names)` | Schedule a flash effect for the given zones |
| `draw(frame, show_camera, show_zones, seg_mask)` | Composite and return the final display frame |

---

### `_calibrate_zones.py`

Interactive utility for adjusting drum zone positions to match the physical drum image and a specific camera setup. Run it standalone to visually inspect and tweak `DRUM_ZONES` before updating `config.py`.

---

## Intel RealSense D455 setup

The camera is opened in two modes:
1. **Preferred:** `1280×720 @ 30 fps` colour + depth
2. **Fallback:** device default resolution (when mode 1 is rejected by the device)

Depth data provides an **optional distance filter** — hits can be restricted to hands/feet within a specific distance range from the camera (see `DEPTH_CLAMP_MIN/MAX` in `config.py`).

### USB permissions on Fedora / Linux

```bash
sudo usermod -aG plugdev $USER
# or temporarily:
sudo chmod 666 /dev/bus/usb/*/*
```

### Wayland / XWayland

The application automatically sets `QT_QPA_PLATFORM=xcb` at startup. If the window still does not appear:

```bash
export GDK_BACKEND=x11
python main.py
```

---

## Customisation

### Adding a new drum zone

1. Add an entry to `DRUM_ZONES` in `config.py` — format `(cx, cy, rx, ry)` at 1280×720
2. Add the sound mapping to `DRUM_SOUNDS` in `config.py`
3. Add a display colour to `ZONE_COLORS` in `overlay.py`
4. Place the `.wav` file in `sounds/`

### Tuning detection sensitivity

| Symptom | Fix |
|---|---|
| Too many false hits (hands) | Increase `HAND_ENTRY_THRESHOLD` (e.g. 8) |
| Hits not detected (hands) | Decrease `HAND_ENTRY_THRESHOLD` (e.g. 2) |
| Too many false hits (feet) | Increase `FOOT_VELOCITY_THRESHOLD` |
| Rapid double-triggers | Increase `HIT_COOLDOWN_MS` (e.g. 250) |

### Filtering by RealSense depth

To ignore hits from hands farther than 1.5 m from the camera, add the following inside `HitDetector._check_wrists()` after `dy >= HAND_ENTRY_THRESHOLD`:

```python
depth = state.depth.get(key, 0)
if depth > 0 and depth > 1.5:   # hand too far away – ignore
    continue
```

### Switching the MediaPipe model

In `pose_tracker.py`, change `_MODEL_FILE` and `_MODEL_URL` to one of:

| Model file | Speed | Accuracy |
|---|---|---|
| `pose_landmarker_lite.task` | Fastest | Lower |
| `pose_landmarker_full.task` | Balanced | **Default** |
| `pose_landmarker_heavy.task` | Slowest | Highest |

---

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `cv2.namedWindow` error | `opencv-python-headless` installed | `pip install opencv-contrib-python` |
| `mp.solutions` AttributeError | mediapipe < 0.10 | Upgrade mediapipe; the project uses Tasks API |
| `pygame` build error | Missing SDL2 wheel for Python 3.14 | `pip install pygame-ce` |
| RealSense `Couldn't resolve` | Missing USB permissions or wrong stream mode | Add user to `plugdev` group; `camera.py` automatic fallback handles mode mismatch |
| No window under Wayland | GTK/Qt backend issue | `export GDK_BACKEND=x11` or `export QT_QPA_PLATFORM=xcb` |
| Model not downloading | No internet connection | Manually download from `storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task` and place in `models/` |
| Sounds not playing | Missing `.wav` files | Ensure all files listed in `DRUM_SOUNDS` / `PEDAL_SOUNDS` exist in `sounds/` |
| Zones misaligned | Camera resolution differs from 1280×720 | `overlay.py` scales zones dynamically; re-calibrate zones using `_calibrate_zones.py` |
