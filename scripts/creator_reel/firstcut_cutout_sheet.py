#!/usr/bin/env python3
"""cutout-sheet.png: per clip, the matte outline (yellow), a test logo and a test card behind the head, and zoomed crops of the glasses edge, the head top and the microphone edge.
The avatar is scaled once with Lanczos (no sharpening); the matte is scaled the same way."""
import json, subprocess
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[2]; O = ROOT / ".build/firstcut"; R = ROOT / "projects/creator-reel-sample/review"
def grab(path, k, w, h, pix):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"select=eq(n\\,{k})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", pix, "-"], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(h, w, 3) if pix == "bgr24" else np.frombuffer(r, np.uint8).reshape(h, w)
logo = cv2.imread(str(ROOT / "projects/creator-reel-sample/assets/logos/logo-claude-clean.png"), cv2.IMREAD_UNCHANGED)
def over(dst, src, x, y):
    h, w = src.shape[:2]; x0, y0 = max(0, x), max(0, y); x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]; a = (s[..., 3:4] / 255.0) if s.shape[2] == 4 else 1.0; dst[y0:y1, x0:x1] = (s[..., :3] * a + dst[y0:y1, x0:x1] * (1 - a)).astype(np.uint8)
rows = []; summary = {}
for n in range(1, 10):
    nf = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(O / f"video/clip{n}.mkv")], capture_output=True, text=True).stdout)
    k = nf // 2; fr = grab(O / f"video/clip{n}.mkv", k, 720, 1280, "bgr24"); m = grab(O / f"matte/clip{n}.mkv", k, 720, 1280, "gray")
    F = cv2.resize(fr, (1080, 1920), interpolation=cv2.INTER_LANCZOS4); M = cv2.resize(m, (1080, 1920), interpolation=cv2.INTER_LANCZOS4)
    out1 = F.copy(); cnt, _ = cv2.findContours((M > 127).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(out1, cnt, -1, (0, 255, 255), 2)
    bgp = F.copy(); cv2.rectangle(bgp, (452, 300), (827, 1070), (219, 130, 37), -1); cv2.putText(bgp, "TEST CARD", (480, 700), 0, 1.6, (255, 255, 255), 4)
    lg = cv2.resize(logo, (300, 300), interpolation=cv2.INTER_AREA); over(bgp, lg, 190, 960)
    a = (M.astype(np.float32) / 255)[..., None]; comp = (F * a + bgp * (1 - a)).astype(np.uint8)
    crops = []
    for (x0, y0) in ((440, 990), (470, 790), (330, 1180)):   # glasses edge, head top, microphone edge
        cc = []
        for img in (out1, comp): cc.append(cv2.resize(img[y0:y0 + 140, x0:x0 + 140], (190, 190), interpolation=cv2.INTER_CUBIC))
        crops.append(np.vstack(cc + [np.zeros((20, 190, 3), np.uint8)]))
    s = lambda im: cv2.resize(im, (225, 400), interpolation=cv2.INTER_AREA)
    row = np.hstack([s(out1), s(comp)] + crops); cv2.putText(row, f"clip {n}", (6, 24), 0, 0.8, (0, 255, 255), 2)
    pad = np.zeros((400, row.shape[1], 3), np.uint8); pad[:row.shape[0]] = row[:400] if row.shape[0] >= 400 else row; rows.append(pad[:400]); 
sheet = np.vstack(rows); hdr = np.full((50, sheet.shape[1], 3), 20, np.uint8)
cv2.putText(hdr, "Cutout: yellow = matte outline | test card + logo behind the head | crops: glasses edge, head top, microphone edge (top: outline, bottom: test composite)", (6, 32), 0, 0.55, (255, 255, 255), 1)
cv2.imwrite(str(R / "cutout-sheet.png"), np.vstack([hdr, sheet])); print(np.vstack([hdr, sheet]).shape)
