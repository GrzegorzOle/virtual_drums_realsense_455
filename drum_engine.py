"""
drum_engine.py – Sound engine.
Tries pygame-ce by default; falls back to sounddevice + soundfile.
"""

import os
import threading
from config import DRUM_SOUNDS, PEDAL_SOUNDS

_BASE = os.path.dirname(__file__)

try:
    import pygame
    pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=256)
    pygame.mixer.init()
    pygame.mixer.set_num_channels(16)
    _BACKEND = "pygame"
except Exception:
    _BACKEND = "sounddevice"

print(f"[DrumEngine] backend: {_BACKEND}")


class DrumEngine:
    def __init__(self):
        self._sounds = {}
        self._load()

    def _load(self):
        # Merge DRUM_SOUNDS and PEDAL_SOUNDS (shared keys reuse the same file)
        all_sounds = {**DRUM_SOUNDS, **PEDAL_SOUNDS}
        for name, rel_path in all_sounds.items():
            full = os.path.join(_BASE, rel_path)
            if not os.path.exists(full):
                print(f"[DrumEngine] Missing file: {full}")
                continue
            if _BACKEND == "pygame":
                import pygame
                snd = pygame.mixer.Sound(full)
                snd.set_volume(0.9)
                self._sounds[name] = snd
            else:
                import soundfile as sf
                import numpy as np
                data, sr = sf.read(full, dtype="float32", always_2d=True)
                self._sounds[name] = (data, sr)

    def play(self, zone_name: str):
        obj = self._sounds.get(zone_name)
        if obj is None:
            return
        if _BACKEND == "pygame":
            obj.play()
        else:
            import sounddevice as sd
            data, sr = obj
            threading.Thread(target=sd.play, args=(data, sr),
                             kwargs={"blocking": False}, daemon=True).start()

    def play_many(self, zones: list):
        for z in zones:
            self.play(z)

    def shutdown(self):
        if _BACKEND == "pygame":
            pygame.mixer.quit()
        else:
            import sounddevice as sd
            sd.stop()
