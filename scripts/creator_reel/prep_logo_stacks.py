#!/usr/bin/env python3
"""GitHub and Claude logos rebuilt as icon plus word, separately: icon 200 px high, word 62 px high, gap 26 px, centred, 1080-wide canvas pixels (no later rescale).
Source pixels come from the unmodified logo files (split at the empty rows between icon and word); only resized with Lanczos. Writes assets/logos/logo-<name>-stack.png
and prints the outline (left/right edge every 6 rows) and the C of 'Claude' for the layout checks."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]; D = ROOT / "projects/creator-reel-sample/assets/logos"
SPLIT = {"github": (0, 538, 582, 830), "claude": (0, 462, 503, 601)}
ICON_H, WORD_H, GAP = 200, 62, 26
out = {}
for n, (a0, a1, b0, b1) in SPLIT.items():
    im = Image.open(D / f"logo-{n}-clean.png").convert("RGBA"); A = np.array(im)[..., 3] > 20
    crop = lambda y0, y1: (lambda r, c: im.crop((c.min(), y0 + r.min(), c.max() + 1, y0 + r.max() + 1)))(np.flatnonzero(A[y0:y1 + 1].any(1)), np.flatnonzero(A[y0:y1 + 1].any(0)))
    icon, word = crop(a0, a1), crop(b0, b1)
    icon = icon.resize((round(icon.width * ICON_H / icon.height), ICON_H), Image.LANCZOS); word = word.resize((round(word.width * WORD_H / word.height), WORD_H), Image.LANCZOS)
    W = max(icon.width, word.width) + 8; H = ICON_H + GAP + WORD_H + 8; cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cv.alpha_composite(icon, ((W - icon.width) // 2, 4)); cv.alpha_composite(word, ((W - word.width) // 2, 4 + ICON_H + GAP)); cv.save(D / f"logo-{n}-stack.png")
    al = np.array(cv)[..., 3] > 20; outline = []
    for y in range(0, H, 6):
        c = np.flatnonzero(al[y: y + 6].any(0))
        if len(c): outline += [[int(c.min()), y], [int(c.max()), y]]
    info = dict(size=[W, H], icon=[icon.width, icon.height], word=[word.width, word.height], outline=outline)
    if n == "claude":     # the C: first run of columns in the word band
        wy0 = 4 + ICON_H + GAP; cols = np.flatnonzero(al[wy0:wy0 + WORD_H].any(0)); first = cols[0]; k = first
        while k + 1 in set(cols.tolist()): k += 1
        rows = np.flatnonzero(al[wy0:wy0 + WORD_H, first:k + 1].any(1)); info["c_box"] = dict(x0=int(first), y0=int(wy0 + rows.min()), x1=int(k), y1=int(wy0 + rows.max()))
    out[n] = info
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "outline"} for k, v in out.items()}))
(ROOT / ".build/firstcut/logo-stacks.json").write_text(json.dumps(out))
