#!/usr/bin/env python3
"""REPORT ONLY (changes nothing): (a) how many text lines of the plan file card are covered by the head, (b) the smallest readable text height in px at final size for every phone card.
Uses the extracted frames in .build/creator-reel-sample/frames/ (made by prep_media.py) and the zones in style.json. Text = light pixels on the dark app background, grouped into line bands."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]
CFG = json.loads((ROOT / "projects/creator-reel-sample/style.json").read_text())
FR = ROOT / ".build/creator-reel-sample/frames"
Z = CFG["zones"]; H = Z["person_head"]
def frames(name): return sorted((FR / name).glob("*.jpg"))
def bands(mask, min_h=3, gap=3):
    rows = np.flatnonzero(mask.sum(1) >= 2); out = []
    if not len(rows): return out
    s = p = rows[0]
    for r in rows[1:]:
        if r - p > gap: out.append((s, p)); s = r
        p = r
    out.append((s, p)); return [(a, b) for a, b in out if b - a + 1 >= min_h]
def textmask(im): return np.array(im.convert("L")).astype(int) > 120

# (a) plan card: lines under the head
P = Z["plan_card"]; x0 = P["cx"] - P["w"] / 2; y0 = P["y"]
fl = frames("plan-file"); res = {}
cov_counts = []
for t in (0.5, 1.5, 2.5, 3.5, 4.4):
    f = fl[min(len(fl) - 1, int(t * 30))]; im = Image.open(f); w, h = im.size; m = textmask(im)
    sx, sy = P["w"] / w, P["h"] / h
    yy, xx = np.mgrid[0:h, 0:w]; X = x0 + xx * sx; Y = y0 + yy * sy
    ell = ((X - (H["x"] + H["w"] / 2)) / (H["w"] / 2)) ** 2 + ((Y - (H["y"] + H["h"] / 2)) / (H["h"] / 2)) ** 2 <= 1
    covered = 0; fully = 0; lines = 0; where = []
    for a, b in bands(m[:, :], 5, 4):
        # a text line: wide enough band (not an icon)
        cols = np.flatnonzero(m[a:b + 1].any(0))
        if len(cols) < 25: continue
        lines += 1; band = m[a:b + 1]; c = (band & ell[a:b + 1]).sum()
        if c: covered += 1; where.append(dict(frame_y=[int(a), int(b)], covered_text_px_final=int(c * sx * sy), text_px_final=int(band.sum() * sx * sy)))
    cov_area = float(ell.mean())
    cov_counts.append(covered)
    res[f"t{t}"] = dict(text_lines_in_frame=lines, text_lines_touched_by_head=covered, card_area_covered_pct=round(100 * cov_area, 1), lines=where)
plan = dict(per_time_s=res, max_text_lines_touched_by_head=max(cov_counts))

# (b) smallest readable text per phone card at final size
sizes = {"agent1-typing": CFG["zones"]["row_cards"]["w"], "agent2-searching": CFG["zones"]["row_cards"]["w"], "agent3-results": CFG["zones"]["row_cards"]["w"], "plan-file": P["w"]}
small = {}
for name, wfin in sizes.items():
    fl = frames(name); allb = []
    for k in np.linspace(0, len(fl) - 1, 8).astype(int):
        im = Image.open(fl[k]); w, h = im.size; sc = wfin / w; m = textmask(im)
        for a, b in bands(m, 3, 2):
            cols = np.flatnonzero(m[a:b + 1].any(0))
            if cols.max() - cols.min() < 60 or b - a + 1 > 60 or (b - a + 1) * sc < 5: continue          # skip icons, single marks and big shapes; a text line spans at least 60 px of the 420 px frame
            allb.append(((b - a + 1) * sc, (b - a + 1), int(a), int(k)))
    allb.sort()
    small[name] = dict(final_card_width_px=wfin, scale_from_420px_frame=round(wfin / 420, 3), smallest_line_height_px=round(allb[0][0], 1),
                       three_smallest_distinct_px=sorted({round(x[0], 1) for x in allb})[:3],
                       median_line_height_px=round(float(np.median([x[0] for x in allb])), 1), p10_line_height_px=round(float(np.percentile([x[0] for x in allb], 10)), 1), n_bands=len(allb))
small["_smallest_card"] = min(((v["p10_line_height_px"], k) for k, v in small.items() if not k.startswith("_")))[1]
out = dict(plan_card_head_cover=plan, smallest_text=small, note="line height = height of the light-pixel band (ascender to descender) at final size; frames sampled at 8 times per clip; reel-playing has no card geometry yet, so it is not measured")
print(json.dumps(out, indent=1))
