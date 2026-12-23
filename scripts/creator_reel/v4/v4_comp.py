#!/usr/bin/env python3
"""v4 compositor: avatar (one Lanczos scale 720x1280 -> 1080x1920, 1:1) < back layer (screens, logos, meme) < avatar through the matte < front layer (titles, capsules, timeline, captions)."""
import json, subprocess
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[3]; O = ROOT / ".build/v4"; GI = json.loads((O / "global.json").read_text())
def grab(path, k, w, h, pix):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"select=eq(n\\,{k})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", pix, "-"], capture_output=True).stdout
    a = np.frombuffer(r, np.uint8); return a.reshape(h, w, 3) if pix == "bgr24" else a.reshape(h, w)
def avatar(t):
    k, f = GI[min(len(GI) - 1, round(t * 30))]; fr = grab(O / f"video/clip{k}.mkv", f, 720, 1280, "bgr24"); m = grab(O / f"matte/clip{k}.mkv", f, 720, 1280, "gray")
    return cv2.resize(fr, (1080, 1920), interpolation=cv2.INTER_LANCZOS4), cv2.resize(m, (1080, 1920), interpolation=cv2.INTER_LANCZOS4)
def over(base, rgba):
    a = rgba[..., 3:4].astype(np.float32) / 255; return rgba[..., :3].astype(np.float32) * a + base.astype(np.float32) * (1 - a)
def mix(F, M, g, c):
    out = over(F, g); a = (M.astype(np.float32) / 255)[..., None]; out = F.astype(np.float32) * a + out * (1 - a); return np.clip(over(out, c) + 0.5, 0, 255).astype(np.uint8)
def composite(t, d):
    F, M = avatar(t); rd = lambda n: cv2.imread(str(Path(d) / n), cv2.IMREAD_UNCHANGED); return mix(F, M, rd(f"still-{t:.2f}.png"), rd(f"still-{t:.2f}-cap.png"))
