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
GL = json.loads((ROOT / "projects/creator-reel-sample/style.json").read_text())["glass"]
def glass(F, m):
    """frosted glass behind the panels in mask m (RGBA from the page, alpha = panel shape x opacity): backdrop blur, brightness 0.9, black tint 0.42, only inside the mask"""
    A = m[..., 3].astype(np.float32) / 255
    if A.max() <= 0.004: return F
    ys, xs = np.nonzero(A > 0.004); pad = int(GL["blur_px"] * 3); y0, y1, x0, x1 = max(0, ys.min() - pad), min(F.shape[0], ys.max() + pad + 1), max(0, xs.min() - pad), min(F.shape[1], xs.max() + pad + 1)
    roi = F[y0:y1, x0:x1].astype(np.float32); bd = cv2.GaussianBlur(roi, (0, 0), GL["blur_px"], borderType=cv2.BORDER_REFLECT) * GL["brightness"] * (1 - GL["tint_black"])
    a = A[y0:y1, x0:x1, None]; out = F.astype(np.float32).copy(); out[y0:y1, x0:x1] = roi * (1 - a) + bd * a; return out
def mix(F, M, g, c, m=None):
    """avatar F < glass < graphics g < avatar through the matte M < captions c"""
    base = glass(F, m) if m is not None else F.astype(np.float32)
    out = over(base, g); a = (M.astype(np.float32) / 255)[..., None]; out = F * a + out * (1 - a); return np.clip(over(out, c) + 0.5, 0, 255).astype(np.uint8)
def composite(t, d):
    F, M = avatar(t); rd = lambda n: cv2.imread(str(Path(d) / n), cv2.IMREAD_UNCHANGED); gp = Path(d) / f"still-{t:.2f}-glass.png"
    return mix(F, M, rd(f"still-{t:.2f}.png"), rd(f"still-{t:.2f}-cap.png"), rd(gp.name) if gp.exists() else None)
if __name__ == "__main__":
    d = sys.argv[2]
    for t in map(float, sys.argv[1].split(",")): cv2.imwrite(str(Path(d) / f"cut-{t:.2f}.png"), composite(t, d))
