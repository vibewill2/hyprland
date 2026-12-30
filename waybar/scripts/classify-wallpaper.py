#!/usr/bin/env python3
import colorsys
import os
import subprocess
import sys
from collections import defaultdict

if len(sys.argv) != 2:
    raise SystemExit("uso: classify-wallpaper.py ARQUIVO")
path = os.path.realpath(sys.argv[1])

cmd = [
    "ffmpeg", "-v", "error", "-i", path,
    "-filter_complex",
    "color=c=0x181825:s=48x48[bg];"
    "[0:v]scale=48:48:flags=bilinear,format=rgba[fg];"
    "[bg][fg]overlay=shortest=1:format=auto,format=rgb24[out]",
    "-map", "[out]", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
]
try:
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20, check=True)
    raw = result.stdout
    if len(raw) != 48 * 48 * 3:
        raise ValueError("amostra da imagem incompleta")
except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired, ValueError):
    raise SystemExit("não consegui ler essa imagem; escolha PNG, JPEG ou WebP")

scores = defaultdict(float)
for i in range(0, len(raw) - 2, 3):
    r, g, b = (raw[i] / 255.0, raw[i + 1] / 255.0, raw[i + 2] / 255.0)
    hue, saturation, value = colorsys.rgb_to_hsv(r, g, b)
    if saturation < 0.18 or value < 0.20:
        continue
    weight = saturation * (value ** 0.7)
    deg = hue * 360
    if 12 <= deg < 70:
        key = "ember-horizon"
    elif 70 <= deg < 112:
        key = "aurora-grove"
    elif 112 <= deg < 188:
        key = "aurora-grove"
    elif 188 <= deg < 265:
        key = "mocha"
    elif 265 <= deg < 350:
        key = "rose-dusk"
    elif deg >= 350 or deg < 12:
        key = "rose-dusk"
    else:
        key = "mocha"
    scores[key] += weight

profile = max(scores, key=scores.get) if scores else "mocha"
print(profile)
