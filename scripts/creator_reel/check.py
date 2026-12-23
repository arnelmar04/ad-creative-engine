#!/usr/bin/env python3
"""Automatic checks for the creator-reel style kit. Fails (exit 1) if any element crosses the Reels margins, two elements overlap,
more than 2 counted items are on screen (except the three-card row), or any text is below its minimum size.
usage: check.py layout <layout.json>     | check.py static <layout.json> | check.py loop <frame-first.png> <frame-last.png>"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
CFG = json.loads((ROOT / "projects/creator-reel-sample/style.json").read_text())
W, H, FPS = CFG["canvas"]["width"], CFG["canvas"]["height"], CFG["canvas"]["fps"]
S = CFG["safe"]; BOX = (S["left"], S["top"], W - S["right"], S["captions_end_y"])
MIN = CFG["min_sizes"]; COUNTED = set(CFG["rules"]["counted_kinds"])

def layout(frames):
    fails, minh, minfs = [], {}, {}
    for fr in frames:
        els = fr["els"]; t = fr["t"]
        vis = {k: v for k, v in els.items() if v["op"] >= 0.02 or v["kind"] in ("fixed", "meta")}
        for k, v in vis.items():
            x0, y0, x1, y1 = v["rect"]
            lim_l = -1e9 if v.get("bleed_left") else BOX[0] - 0.5
            if v["margin"] and (x0 < lim_l or y0 < BOX[1] - 0.5 or x1 > BOX[2] + 0.5 or y1 > BOX[3] + 0.5):
                fails.append(f"t={t:.2f} {k} crosses the margins: rect {v['rect']} box {list(BOX)}")
            need = MIN.get(v["kind"] if v["kind"] in MIN else "anything", MIN["anything"])
            if v["fs"] < max(need, MIN["anything"]):
                fails.append(f"t={t:.2f} {k} text {v['fs']} px below minimum {need}")
            minfs[v["kind"]] = min(minfs.get(v["kind"], 1e9), v["fs"])
            if v["op"] >= 0.99:
                h = y1 - y0; key = k if v["kind"] not in ("card", "label") else v["kind"] + ("-row" if v["group"] else "-single")
                minh[key] = min(minh.get(key, 1e9), round(h, 1))
        ks = list(vis)
        for i in range(len(ks)):
            for j in range(i + 1, len(ks)):
                a, b = vis[ks[i]]["rect"], vis[ks[j]]["rect"]
                if vis[ks[i]].get("unit") == vis[ks[j]].get("unit") and vis[ks[i]].get("unit") is not None and vis[ks[i]]["kind"] == "title": continue
                if {vis[ks[i]]["kind"], vis[ks[j]]["kind"]} == {"fixed", "card"}: continue  # cards may cover the face placeholder
                if min(a[2], b[2]) - max(a[0], b[0]) > 0.5 and min(a[3], b[3]) - max(a[1], b[1]) > 0.5:
                    fails.append(f"t={t:.2f} {ks[i]} overlaps {ks[j]}")
        counted = list({v["unit"]: k for k, v in vis.items() if v["kind"] in COUNTED}.values())
        row = [k for k in counted if vis[k]["group"] == "row"]; other = [k for k in counted if k not in row]
        if row and other: fails.append(f"t={t:.2f} row visible together with {other}")
        elif not row and len(counted) > CFG["rules"]["max_counted_items"]: fails.append(f"t={t:.2f} {len(counted)} counted items: {counted}")
    uniq = list(dict.fromkeys(fails))
    return dict(ok=not fails, failures=uniq[:40], failure_frames=len(fails), min_text_px_by_kind=minfs, min_rest_box_height_px=minh, margins_px=S, box=list(BOX))

def static(frames, eps_px=0.1, eps_op=0.005):
    runs, longest = {}, {}
    moving_any = []
    prev = None
    for fr in frames:
        mv_frame = False
        for k, v in fr["els"].items():
            if v["kind"] in ("fixed", "meta") or v["op"] < 0.02: continue
            p = prev and prev["els"].get(k)
            moved = (not p) or p["op"] < 0.02 or max(abs(a - b) for a, b in zip(v["rect"], p["rect"])) >= eps_px or abs(v["op"] - p["op"]) >= eps_op or v["sig"] != p["sig"]
            if moved: runs[k] = 0; mv_frame = True
            else: runs[k] = runs.get(k, 0) + 1
            longest[k] = max(longest.get(k, 0), runs[k])
        for k in list(runs):
            v = fr["els"].get(k)
            if not v or v["op"] < 0.02: runs[k] = 0
        moving_any.append(mv_frame)
        prev = fr
    best, cur = 0, 0
    for m in moving_any:
        cur = 0 if m else cur + 1; best = max(best, cur)
    per = {k: round(n / FPS, 3) for k, n in longest.items()}
    return dict(eps_px=eps_px, eps_opacity=eps_op, longest_static_per_element_s=per, longest_static_any_element_s=max(per.values()),
                longest_frames_with_nothing_moving_s=round(best / FPS, 3), note="fixed face placeholder and STYLE TEST marker excluded; they are not style elements")

def loop(a, b):
    from PIL import Image
    x = np.array(Image.open(a).convert("RGB")).astype(int); y = np.array(Image.open(b).convert("RGB")).astype(int); d = np.abs(x - y)
    return dict(first=str(a), last=str(b), max_abs_diff=int(d.max()), mean_abs_diff=float(d.mean()), differing_pixels=int((d.sum(2) > 0).sum()), identical=bool(d.max() == 0))

if __name__ == "__main__":
    m = sys.argv[1]
    if m == "loop": r = loop(sys.argv[2], sys.argv[3])
    else:
        fr = json.loads(Path(sys.argv[2]).read_text()); r = layout(fr) if m == "layout" else static(fr)
    print(json.dumps(r, indent=1)); sys.exit(0 if r.get("ok", r.get("identical", True)) else 1)
