#!/usr/bin/env python3
"""Gmail and WhatsApp logos from Arnel's own files (IMG_2367 Gmail, IMG_2365 WhatsApp).
Gmail: the watermark strip at the bottom is cropped off (rows from y=1100), the baked-in grey/white checkerboard is removed by colour (neutral light pixels reachable from the border or the open gap),
then a 1 px fringe where the logo blended with the checkerboard is removed and the edge feathered 0.6 px. Nothing else is changed. WhatsApp: used as is (already transparent), only trimmed to its tile.
Scale: each logo is drawn at ~44,000 px2 box area. Writes assets/logos/logo-gmail-clean.png, logo-whatsapp-clean.png, .build/firstcut/logo-cutouts.json (outline) and review/gmail-edge-zoom.png."""
import json
from pathlib import Path
import numpy as np, cv2
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]; D = ROOT / "projects/creator-reel-sample/assets/logos"; out = {}
a = np.array(Image.open(D / "logo-gmail-source.png").convert("RGBA"))[:1100, :, :3]
mx, mn = a.max(2).astype(int), a.min(2).astype(int); bg = ((mx - mn) <= 6) & (mn >= 215)       # neutral light = checkerboard (white and grey squares)
lab = cv2.connectedComponents(bg.astype(np.uint8), connectivity=4)[1]; border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
bgm = np.isin(lab, list(border)); fg = (~bgm).astype(np.uint8)
fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
fg = cv2.erode(fg, np.ones((3, 3), np.uint8)); alpha = cv2.GaussianBlur(fg.astype(np.float32), (0, 0), 0.6)
rgba = np.dstack([a, (alpha * 255).astype(np.uint8)]); ys, xs = np.nonzero(alpha > 0.9); rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy(); rgba[[0, -1], :, 3] = 0; rgba[:, [0, -1], 3] = 0
Image.fromarray(rgba).save(D / "logo-gmail-clean.png")
w = np.array(Image.open(D / "logo-whatsapp-source.png").convert("RGBA")); ys, xs = np.nonzero(w[..., 3] > 8); w = w[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; Image.fromarray(w).save(D / "logo-whatsapp-clean.png")
for n, im in (("gmail", rgba), ("whatsapp", w)):
    al = im[..., 3] > 20; H, W = al.shape; ol = []
    for y in range(0, H, 6):
        c = np.flatnonzero(al[y:y + 6].any(0))
        if len(c): ol += [[int(c.min()), y], [int(c.max()), y]]
    out[n] = dict(size=[W, H], px_scale=round((44000 / (W * H)) ** 0.5, 4), outline=ol)
(ROOT / ".build/firstcut/logo-cutouts.json").write_text(json.dumps(out))
# edge zoom: the left blue leg, the V of the M and a corner, 6x nearest, shown over a mid-dark background so any halo shows
bgc = np.full(rgba.shape[:2] + (3,), (40, 32, 28), np.uint8); al = rgba[..., 3:4] / 255.0; comp = (rgba[..., :3] * al + bgc * (1 - al)).astype(np.uint8)
crops = [comp[330:490, 0:160], comp[520:680, 440:600], comp[0:160, 0:160]]
big = np.hstack([cv2.resize(c, (480, 480), interpolation=cv2.INTER_NEAREST) for c in crops]); cv2.imwrite(str(ROOT / "projects/creator-reel-sample/review/gmail-edge-zoom.png"), big[..., ::-1])
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "outline"} for k, v in out.items()}))
