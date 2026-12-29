"""Make a quiet background chord bed with NumPy, so that the film needs no licensed music. Run after narrate.py."""
import json
import wave
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent / "out"
total, rate = json.loads((OUT / "timing.json").read_text())["total"], 44100
t = np.arange(int(total * rate)) / rate
chords = [(110, 220, 261.63, 329.63, 493.88), (87.31, 174.61, 220, 329.63, 392), (130.81, 196, 261.63, 329.63, 392), (98, 196, 246.94, 293.66, 440)]
mix, length = np.zeros((len(t), 2)), 8.0
for k in range(int(total / length) + 1):
    x = t - k * length
    shape = np.clip((x + 1.5) / 3, 0, 1) * np.clip((length + 1.5 - x) / 3, 0, 1)
    shape = shape * shape * (3 - 2 * shape)
    for n, f in enumerate(chords[k % 4]):
        for side, bend in enumerate((.9985, 1.0015)):
            tone = np.sin(2 * np.pi * f * bend * t) + .25 * np.sin(4 * np.pi * f * bend * t + n)
            mix[:, side] += shape * tone * (.9 + .1 * np.sin(2 * np.pi * (.07 + .02 * n) * t + n)) / (1 + n * .6)
mix *= (np.clip(t / 2, 0, 1) * np.clip((total - t) / 2.5, 0, 1))[:, None]
mix = mix / np.abs(mix).max() * .5
with wave.open(str(OUT / "music.wav"), "wb") as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(rate); f.writeframes((mix * 32767).astype("<i2").tobytes())
print("music", round(total, 1), "s")
