#!/usr/bin/env python3
"""Phase 2: composite the first cut. avatar (Lanczos 720x1280 -> 1080x1920, 1:1) < graphics layer < avatar through the matte < captions, 30 fps, then mux the final mix (AAC).
Needs: node render.mjs layers .build/firstcut/render (SC=firstcut), firstcut_mix.py (mix.wav). Writes output/creator-reel-sample/reel-first-cut.mp4 (not committed when large)."""
import json, subprocess, sys
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[2]; O = ROOT / ".build/firstcut"; GI = json.loads((O / "global.json").read_text()); N = len(GI)
OUT = ROOT / "output/creator-reel-sample"; OUT.mkdir(parents=True, exist_ok=True)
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
def over(base, rgba):
    a = rgba[..., 3:4].astype(np.float32) / 255; return rgba[..., :3] * a + base * (1 - a)
tmp = OUT / "video-only.mp4"
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", "30", "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
for i in range(N):
    k, f = GI[i]; fr, m = get(k, f); F = cv2.resize(fr, (1080, 1920), interpolation=cv2.INTER_LANCZOS4).astype(np.float32); M = cv2.resize(m, (1080, 1920), interpolation=cv2.INTER_LANCZOS4)
    g = cv2.imread(str(O / f"render/g/{i:04d}.png"), cv2.IMREAD_UNCHANGED); c = cv2.imread(str(O / f"render/c/{i:04d}.png"), cv2.IMREAD_UNCHANGED)
    out = over(F, g); a = (M.astype(np.float32) / 255)[..., None]; out = F * a + out * (1 - a); out = over(out, c)
    ff.stdin.write(np.clip(out + 0.5, 0, 255).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait()
final = OUT / "reel-first-cut.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-i", str(O / "mix.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", str(final)], check=True)
tmp.unlink(); print(final, final.stat().st_size)
