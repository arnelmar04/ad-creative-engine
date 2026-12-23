#!/usr/bin/env python3
"""v5 key rows: REAL pixels of the Top and Bottom rows of the safe-zone recording (label crop x 40-260, value crop x 900-1130, rows y 1500-1600 and 1615-1715 of the 1170x2532 frame),
trimmed to the ink, scaled 2.0x (Lanczos), the empty gap between label and value closed. Output .build/v5/keyrows.png (derived from the recording, not committed)."""
import subprocess, json
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[3]; REC = ROOT / "projects/creator-reel-sample/assets/recordings/ScreenRecording_12-22-2026_4-49-38PM_1.MOV"; O = ROOT / ".build/v5"; O.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "4.2667", "-i", str(REC), "-frames:v", "1", str(O / "a3.png")], check=True)
im = cv2.imread(str(O / "a3.png")); bg = im[1500:1600, 20:30].reshape(-1, 3).mean(0)
rows = [(1500, 1600), (1615, 1715)]
def trim(c):
    d = np.abs(c.astype(int) - bg).sum(2) > 60; xs = np.nonzero(d.any(0))[0]; return c[:, max(0, xs.min() - 6): xs.max() + 7]
S, GAP, VG = 2.0, 20, 24; B = bg.astype(np.uint8)
parts = [(trim(im[a:b, 40:260]), trim(im[a:b, 900:1130])) for a, b in rows]
lw = max(l.shape[1] for l, v in parts); vw = max(v.shape[1] for l, v in parts); up = lambda x: cv2.resize(x, None, fx=S, fy=S, interpolation=cv2.INTER_LANCZOS4)
fin = []
for l, v in parts:
    h = l.shape[0]; row = np.hstack([l, np.tile(B, (h, lw - l.shape[1], 1)), np.tile(B, (h, int(GAP / S), 1)), np.tile(B, (h, vw - v.shape[1], 1)), v]); fin.append(up(row))
w = fin[0].shape[1]; img = np.vstack([fin[0], np.tile(B, (VG, w, 1)), fin[1]]); cv2.imwrite(str(O / "keyrows.png"), img); print(img.shape, bg)
