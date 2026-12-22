#!/usr/bin/env python3
"""Stills of the first cut with the real avatar: avatar (one Lanczos scale, 1:1) < graphics < avatar through the matte < captions.
usage: firstcut_stills.py <t1,t2,...> <outdir>  -> <outdir>/cut-<t>.png ; plus sheet helpers (see firstcut_sheets.py)"""
import json, subprocess, sys, os
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[2]; O = ROOT / ".build/firstcut"
GI = json.loads((O / "global.json").read_text())
def grab(path, k, w, h, pix):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"select=eq(n\\,{k})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", pix, "-"], capture_output=True).stdout
    a = np.frombuffer(r, np.uint8); return a.reshape(h, w, 3) if pix == "bgr24" else a.reshape(h, w)
def avatar(t):
    k, f = GI[min(len(GI) - 1, round(t * 30))]; fr = grab(O / f"video/clip{k}.mkv", f, 720, 1280, "bgr24"); m = grab(O / f"matte/clip{k}.mkv", f, 720, 1280, "gray")
    return cv2.resize(fr, (1080, 1920), interpolation=cv2.INTER_LANCZOS4), cv2.resize(m, (1080, 1920), interpolation=cv2.INTER_LANCZOS4)
def over(base, rgba):
    a = rgba[..., 3:4].astype(np.float32) / 255; return (rgba[..., :3] * a + base * (1 - a)).astype(np.uint8)
def composite(t, d):
    F, M = avatar(t); g = cv2.imread(str(Path(d) / f"still-{t:.2f}.png"), cv2.IMREAD_UNCHANGED); c = cv2.imread(str(Path(d) / f"still-{t:.2f}-cap.png"), cv2.IMREAD_UNCHANGED)
    out = over(F, g); a = (M.astype(np.float32) / 255)[..., None]; out = (F * a + out * (1 - a)).astype(np.uint8); return over(out, c)
if __name__ == "__main__":
    d = sys.argv[2]
    for t in map(float, sys.argv[1].split(",")): cv2.imwrite(str(Path(d) / f"cut-{t:.2f}.png"), composite(t, d))
