#!/usr/bin/env python3
import colorsys
import subprocess
import sys
import os
import tempfile
from collections import defaultdict

if len(sys.argv) != 2:
    raise SystemExit("uso: classify-wallpaper.py ARQUIVO")
path = os.path.realpath(sys.argv[1])
scratch = os.path.join(os.path.expanduser("~"), ".hermes", "cache", "scratch")
fd, raw_path = tempfile.mkstemp(prefix="wallpaper-sample-", suffix=".rgb", dir=scratch)
os.close(fd)
cmd = ["magick", path, "-auto-orient", "-background", "#181825", "-alpha", "remove", "-alpha", "off", "-resize", "48x48!", "-depth", "8", f"RGB:{raw_path}"]
try:
    subprocess.run(cmd, stderr=subprocess.DEVNULL, timeout=20, check=True)
    with open(raw_path, "rb") as f:
        raw = f.read()
except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
    raise SystemExit("não consegui ler essa imagem; escolha PNG, JPEG ou WebP")
finally:
    try:
        os.unlink(raw_path)
    except FileNotFoundError:
        pass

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
