"""
config.py – Configuration constants for Virtual Drums
Zone positions calibrated to drums.jpg (1536×1024).
RealSense stream assumed at 1280×720; scale factor maps
screen coordinates to the same zones.
"""

# ─── Image / screen resolution ────────────────────────────────────────────────
STREAM_W = 1280
STREAM_H = 720

# ─── Hit zone positions (cx, cy, rx, ry) in pixels at 1280×720 ───────────────
# Format: (center_x, center_y, radius_x, radius_y)
# Measured proportionally from drums.jpg
DRUM_ZONES = {
    # Cymbals
    "hi_hat":      (1007,  133,  85,  28),
    "crash_left":  ( 964,  218,  75,  25),
    "ride":        ( 283,  132,  90,  28),
    "crash_right": ( 234,  226,  70,  24),
    # Rack toms
    "tom_hi":      ( 883,  314,  70,  52),
    "tom_mid":     ( 354,  313,  70,  52),
    # Snare and floor tom
    "snare":       ( 753,  266,  82,  58),
    "tom_floor":   ( 522,  281,  85,  58),
    # Bass drum
    "bass_drum":   ( 587,  432, 125,  88),
}

# ─── Zone → sound mapping ─────────────────────────────────────────────────────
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

# ─── Detection thresholds ─────────────────────────────────────────────────────
# Minimum downward speed (px/frame) to register a wrist zone entry as a hit
HAND_ENTRY_THRESHOLD = 4        # px/frame – wrist entering zone from above

# Minimum downward speed of ankle inside a pedal zone
FOOT_VELOCITY_THRESHOLD = 4     # px/frame in 1280×720 (≈ 120 px/s at 30 fps)

# Lock-out time after a hit [ms] – prevents multiple triggers
HIT_COOLDOWN_MS = 180

# ─── Pedal zones – foot detection ────────────────────────────────────────────
# Feet STAY inside the zone → velocity-based detection (not entry-based).
# Large ellipses at the bottom of the 1280×720 frame where ankles actually are.
# (cx, cy, rx, ry) – adjust cy if camera shows feet higher or lower.
PEDAL_ZONES = {
    # Right foot (bass) – appears on the LEFT side of screen (unmirrored camera)
    "bass_drum":    (430, 620, 180, 80),
    # Left foot (hi-hat pedal) – appears on the RIGHT side of screen
    "hi_hat_pedal": (850, 620, 180, 80),
}

# Sound mapping for pedal zones
PEDAL_SOUNDS = {
    "bass_drum":    "sounds/bass_drum.wav",
    "hi_hat_pedal": "sounds/hi_hat.wav",
}

# ─── MediaPipe Pose ───────────────────────────────────────────────────────────
MP_MODEL_COMPLEXITY   = 1       # 0/1/2 – speed vs. accuracy trade-off
MP_SMOOTH_LANDMARKS   = True
MP_MIN_DETECTION_CONF = 0.6
MP_MIN_TRACKING_CONF  = 0.5

# ─── RealSense ────────────────────────────────────────────────────────────────
RS_COLOR_W = 1280
RS_COLOR_H = 720
RS_DEPTH_W = 1280
RS_DEPTH_H = 720
RS_FPS     = 30

# Depth range (m) – values outside this are zeroed out (background removal)
DEPTH_CLAMP_MIN = 0.3
DEPTH_CLAMP_MAX = 3.0

# ─── Overlay ──────────────────────────────────────────────────────────────────
OVERLAY_ALPHA = 0.45            # drum image blend ratio over camera frame
HIT_FLASH_MS  = 80              # zone highlight duration after a hit [ms]
