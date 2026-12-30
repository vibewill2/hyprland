#!/usr/bin/env python3
"""Stream CAVA's raw audio bars as Waybar custom-module JSON."""

import json
import os
import subprocess
import sys
import tempfile
from shutil import which

BARS = 12
FRAMERATE = 30
GLYPHS = " ▁▂▃▄▅▆▇█"

CONFIG = f"""[general]
framerate = {FRAMERATE}
bars = {BARS}
autosens = 1

[input]
method = pulse
source = auto

[output]
method = raw
raw_target = /dev/stdout
data_format = binary
bit_format = 8bit

[smoothing]
noise_reduction = 35
"""


def emit(text, css_class="cava"):
    print(json.dumps({"text": text, "class": css_class, "tooltip": "Visualizador de áudio • CAVA"}), flush=True)


def main():
    if not which("cava"):
        emit("CAVA indisponível", "cava-error")
        return 1

    config_path = None
    process = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", prefix="waybar-cava-", suffix=".conf", delete=False) as config:
            config.write(CONFIG)
            config_path = config.name

        process = subprocess.Popen(
            ["cava", "-p", config_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0,
        )
        assert process.stdout is not None

        while True:
            frame = bytearray()
            while len(frame) < BARS:
                chunk = process.stdout.read(BARS - len(frame))
                if not chunk:
                    if process.poll() is not None:
                        if frame:
                            frame.extend(b"\0" * (BARS - len(frame)))
                        else:
                            return 0
                        break
                    continue
                frame.extend(chunk)

            text = "".join(GLYPHS[min(8, (value * 9) // 256)] for value in frame)
            emit(text)
    except BrokenPipeError:
        return 0
    except OSError as exc:
        emit("CAVA indisponível", "cava-error")
        print(f"cava-waybar: {exc}", file=sys.stderr)
        return 1
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                process.kill()
        if config_path:
            try:
                os.unlink(config_path)
            except OSError:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
