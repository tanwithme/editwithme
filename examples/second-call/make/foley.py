"""Synthesize the clock's original tick, latch and whistle track. No samples."""

import math
import random
import struct
import sys
import wave
from pathlib import Path

rate = 48000
samples = [0.0] * (5 * rate)
rand = random.Random(127)


def hit(start, freq, gain):
    offset = round(start * rate)
    for i in range(int(0.14 * rate)):
        t = i / rate
        if i + offset >= len(samples):
            return
        impulse = rand.uniform(-1, 1) * math.exp(-410 * t)
        note = math.sin(math.tau * freq * t) * math.exp(-59 * t)
        overtone = math.sin(math.tau * freq * 2.73 * t) * math.exp(-122 * t)
        samples[i + offset] += gain * (impulse + 0.7 * note + 0.34 * overtone) * min(1, t * 2200)


def whistle(start, pitch):
    offset = round(start * rate)
    duration = 0.235
    for i in range(int(duration * rate)):
        t = i / rate
        phase = math.tau * pitch * (t + 0.0034 * (1 - math.exp(-32 * t)) - 0.094 * t * t)
        breath = rand.uniform(-1, 1) * 0.026 * math.exp(-17 * t)
        env = math.sin(math.pi * t / duration) ** 0.55
        whistle_tone = math.sin(phase) + 0.085 * math.sin(phase * 2) + 0.03 * math.sin(phase * 3)
        samples[i + offset] += 0.29 * env * (whistle_tone + breath)


for beat in range(10):
    hit(beat * 0.5 + 0.024, 1132 if beat % 2 else 894, 0.086)
    hit(beat * 0.5 + 0.032, 2190, 0.029)
for frame in (5, 75):
    hit((frame - 1) / 24, 371, 0.155)
    hit((frame - 1) / 24 + 0.028, 994, 0.065)
for frame in (16, 84):
    hit((frame - 1) / 24, 523, 0.119)
for frame in (46, 112):
    hit((frame - 1) / 24, 280, 0.235)
    hit((frame - 1) / 24 + 0.019, 580, 0.136)
whistle(18 / 24, 987.77)
whistle(85 / 24, 783.99)

out = Path(sys.argv[1])
with out.open("xb") as raw, wave.open(raw, "wb") as wavefile:
    wavefile.setparams((2, 2, rate, 0, "NONE", "NONE"))
    for i, x in enumerate(samples):
        left = x + (0.087 * samples[i - 1203] if i >= 1203 else 0.0)
        right = 0.96 * x + (0.103 * samples[i - 1768] if i >= 1768 else 0.0)
        wavefile.writeframesraw(struct.pack("<hh", round(47000 * left), round(47000 * right)))
