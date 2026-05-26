"""
_calibrate_zones.py – Interactive drum zone calibration tool.

HOW TO USE:
  1. Run: python _calibrate_zones.py
  2. Click LEFT mouse button precisely on the centre of each drum element
     (in the order shown on screen)
  3. RIGHT mouse button undoes the last click
  4. After all 9 elements are marked, results are automatically saved
     to config.py (backup created as config.py.bak)
  5. Press Q to quit at any time (partial results are saved too)
"""
import cv2
import os
import shutil

IMG_PATH    = os.path.join(os.path.dirname(__file__), "drums.jpg")
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.py")
REF_W, REF_H = 1280, 720

DRUM_ORDER = [
    ("hi_hat",      (85, 28),  "LEFT hi-hat cymbal (top)"),
    ("crash_left",  (75, 25),  "LEFT crash cymbal"),
    ("ride",        (90, 28),  "RIGHT ride cymbal (top)"),
    ("crash_right", (70, 24),  "RIGHT crash cymbal"),
    ("tom_hi",      (70, 52),  "LEFT rack tom"),
    ("tom_mid",     (70, 52),  "RIGHT rack tom"),
    ("snare",       (82, 58),  "Snare drum"),
    ("tom_floor",   (85, 58),  "Floor tom (right)"),
    ("bass_drum",   (125, 88), "Bass drum (centre)"),
]

img_src  = cv2.imread(IMG_PATH)
img_disp = cv2.resize(img_src, (REF_W, REF_H))

cursor_pos = [0, 0]
clicks     = []   # [(name, rx, ry, x, y), ...]
idx        = 0

COLORS = {
    "hi_hat": (0,210,210), "crash_left": (0,210,210),
    "ride": (0,210,210),   "crash_right": (0,210,210),
    "tom_hi": (30,120,230),"tom_mid": (30,120,230),
    "snare": (30,200,60),  "tom_floor": (30,120,230),
    "bass_drum": (30,30,230),
}

def draw():
    out = img_disp.copy()

    for name, rx, ry, x, y in clicks:
        col = COLORS[name]
        cv2.ellipse(out, (x, y), (rx, ry), 0, 0, 360, col, 2)
        cv2.circle(out, (x, y), 5, (255, 255, 0), -1)
        cv2.putText(out, name, (x - rx, y - ry - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (220, 220, 220), 1)

    mx, my = cursor_pos
    cv2.line(out, (mx - 20, my), (mx + 20, my), (0, 255, 255), 1)
    cv2.line(out, (mx, my - 20), (mx, my + 20), (0, 255, 255), 1)
    cv2.putText(out, f"({mx},{my})", (mx + 10, my - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)

    if idx < len(DRUM_ORDER):
        name, _, desc = DRUM_ORDER[idx]
        col = COLORS[name]
        bar = f"  [{idx+1}/{len(DRUM_ORDER)}]  Click centre: {desc}  ({name})  "
        cv2.rectangle(out, (0, 0), (REF_W, 44), (30, 30, 30), -1)
        cv2.putText(out, bar, (8, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, col, 2)
    else:
        cv2.rectangle(out, (0, 0), (REF_W, 44), (0, 80, 0), -1)
        cv2.putText(out, "  Done! Results saved to config.py  [Q] quit",
                    (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 100), 2)

    cv2.putText(out, "LMB = mark   RMB = undo   Q = quit & save",
                (10, REF_H - 8), cv2.FONT_HERSHEY_SIMPLEX,
                0.42, (160, 160, 160), 1)
    return out

def save_config():
    lines = ["DRUM_ZONES = {\n"]
    sections = [
        ("# Cymbals",           ["hi_hat","crash_left","ride","crash_right"]),
        ("# Rack toms",         ["tom_hi","tom_mid"]),
        ("# Snare and floor tom", ["snare","tom_floor"]),
        ("# Bass drum",         ["bass_drum"]),
    ]
    data = {name: (rx, ry, x, y) for name, rx, ry, x, y in clicks}
    for comment, names in sections:
        lines.append(f"    {comment}\n")
        for n in names:
            if n in data:
                rx, ry, cx, cy = data[n]
                lines.append(f'    "{n}": ({cx:4d}, {cy:4d}, {rx:3d}, {ry:3d}),\n')
    lines.append("}\n")

    with open(CONFIG_PATH, "r") as f:
        src = f.read()

    import re
    new_block = "".join(lines)
    src_new = re.sub(
        r"DRUM_ZONES\s*=\s*\{[^}]*\}",
        new_block.rstrip("\n"),
        src, flags=re.DOTALL
    )
    shutil.copy(CONFIG_PATH, CONFIG_PATH + ".bak")
    with open(CONFIG_PATH, "w") as f:
        f.write(src_new)
    print(f"\n[OK] config.py updated (backup: config.py.bak)")
    print_result()

def print_result():
    print("\n=== DRUM_ZONES ===")
    for name, rx, ry, x, y in clicks:
        print(f'    "{name}": ({x:4d}, {y:4d}, {rx:3d}, {ry:3d}),')

def on_mouse(event, x, y, flags, param):
    global idx
    cursor_pos[0], cursor_pos[1] = x, y
    if event == cv2.EVENT_LBUTTONDOWN and idx < len(DRUM_ORDER):
        name, (rx, ry), desc = DRUM_ORDER[idx]
        clicks.append((name, rx, ry, x, y))
        print(f"  [{idx+1}] {name}: ({x}, {y})")
        idx += 1
        if idx == len(DRUM_ORDER):
            save_config()
    elif event == cv2.EVENT_RBUTTONDOWN and clicks:
        rem = clicks.pop()
        idx -= 1
        print(f"  Undone: {rem[0]}")

cv2.namedWindow("Zone Calibration", cv2.WINDOW_NORMAL)
cv2.resizeWindow("Zone Calibration", REF_W, REF_H)
cv2.setMouseCallback("Zone Calibration", on_mouse)

print("=" * 55)
print(" DRUM ZONE CALIBRATION")
print("=" * 55)
print("Click LEFT mouse button on the centre of each element:")
for i, (name, _, desc) in enumerate(DRUM_ORDER):
    print(f"  {i+1:2}. {desc:35s} ({name})")
print()

while True:
    cv2.imshow("Zone Calibration", draw())
    key = cv2.waitKey(10) & 0xFF
    if key == ord('q'):
        if clicks and idx < len(DRUM_ORDER):
            print("\n[!] Not all points marked – saving what we have.")
            save_config()
        break

cv2.destroyAllWindows()
print("Closed.")
