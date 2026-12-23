#!/usr/bin/env python3
"""v5 gap numbers: ink boxes (alpha > 25) of single elements rendered alone, then the minimum distance between ink masks.
usage: v5_gaps.py <t> <id> <id> ...   (an id may be 'a,b' for a group rendered together)   -> prints a table and writes review/v5-gaps-<t>.json"""
import json, subprocess, sys
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[3]; D = ROOT / ".build/v5/ink"; D.mkdir(parents=True, exist_ok=True)
import os; THR = int(os.environ.get("THR", "25")); t = sys.argv[1]; ids = sys.argv[2:]
subprocess.run(["node", str(Path(__file__).parent / "v4_render.mjs"), "ink", str(D), f"{t}|{';'.join(ids)}"], check=True, cwd=ROOT, capture_output=True)
M = {}
for i in ids:
    k = i.replace(",", "+"); m = np.zeros((1920, 1080), bool)
    for L in "gc":
        a = cv2.imread(str(D / f"ink-{k}-{L}.png"), cv2.IMREAD_UNCHANGED)
        if a is not None: m |= a[..., 3] > THR
    M[i] = m
def box(m):
    ys, xs = np.nonzero(m); return None if len(xs) == 0 else [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
def dist(a, b):
    if not a.any() or not b.any(): return None
    return float(cv2.distanceTransform((~a).astype(np.uint8), cv2.DIST_L2, 5)[b].min())
out = dict(t=float(t), ink_boxes={i: box(M[i]) for i in ids}, gaps={})
for x in range(len(ids)):
    for y in range(x + 1, len(ids)):
        d = dist(M[ids[x]], M[ids[y]]); out["gaps"][f"{ids[x]} | {ids[y]}"] = None if d is None else round(d, 1)
print(json.dumps(out, indent=1)); (REVIEW / f"v5-gaps-{t}.json").write_text(json.dumps(out, indent=1))
