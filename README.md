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