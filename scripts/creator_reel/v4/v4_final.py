#!/usr/bin/env python3
"""v4 Phase 2: composite. avatar (Lanczos 720x1280 -> 1080x1920, 1:1) < graphics layer < avatar through the matte < captions, 30 fps, then mux the final mix (AAC).
Needs: node v4_render.mjs layers .build/v4/render, v4_mix.py (mix.wav). Writes output/creator-reel-sample/reel-v4.mp4 (not committed when large)."""
import json, subprocess, sys
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
import numpy as np, cv2
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import v4_comp as FS
ROOT = Path(__file__).resolve().parents[3]; O = ROOT / ".build/v4"; GI = json.loads((O / "global.json").read_text()); N = len(GI)
FINAL = ROOT / PLAN["output"]; OUT = FINAL.parent; OUT.mkdir(parents=True, exist_ok=True); ENC = PLAN["encode"]
def reader(path, w, h, pix):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", pix, "-"], stdout=subprocess.PIPE); n = w * h * (3 if pix == "bgr24" else 1)
    while True:
        b = p.stdout.read(n)
        if len(b) < n: return
        yield np.frombuffer(b, np.uint8).reshape((h, w, 3) if pix == "bgr24" else (h, w))
cur = {}; cache = {}
def get(k, f):      # sequential decode per clip; a frozen frame repeats the same index
    if k not in cur or cur[k][0] > f: cur[k] = [-1, reader(O / f"video/clip{k}.mkv", 720, 1280, "bgr24"), reader(O / f"matte/clip{k}.mkv", 720, 1280, "gray")]; cache.pop(k, None)
    c = cur[k]
    while c[0] < f: c[0] += 1; cache[k] = (next(c[1]), next(c[2]))
    return cache[k]
tmp = OUT / "video-only.mp4"
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", "30", "-i", "-", "-c:v", "libx264", "-crf", str(ENC["crf"]), "-preset", ENC["preset"], "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
for i in range(N):
    k, f = GI[i]; fr, m = get(k, f); F = cv2.resize(fr, (1080, 1920), interpolation=cv2.INTER_LANCZOS4).astype(np.float32); M = cv2.resize(m, (1080, 1920), interpolation=cv2.INTER_LANCZOS4)
    g = cv2.imread(str(O / f"render/g/{i:04d}.png"), cv2.IMREAD_UNCHANGED); c = cv2.imread(str(O / f"render/c/{i:04d}.png"), cv2.IMREAD_UNCHANGED)
    ff.stdin.write(FS.mix(F, M, g, c).tobytes())
ff.stdin.close(); ff.wait()
final = FINAL
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-i", str(O / "mix.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", ENC["audio_bitrate"], "-ar", str(ENC["audio_rate"]), str(final)], check=True)
tmp.unlink(); print(final, final.stat().st_size)
