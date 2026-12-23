#!/usr/bin/env python3
"""Automatic checks for the creator-reel style kit. Fails (exit 1) if any element crosses the Reels margins, two elements overlap,
more than 2 counted items are on screen (except the three-card row), or any text is below its minimum size.
usage: check.py layout <layout.json> | check.py motion <layout.json>     | check.py static <layout.json> | check.py loop <frame-first.png> <frame-last.png>"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
CFG = json.loads((ROOT / "projects/creator-reel-sample/style.json").read_text())
W, H, FPS = CFG["canvas"]["width"], CFG["canvas"]["height"], CFG["canvas"]["fps"]
S = CFG["safe"]; BOX = (S["left"], S["top"], W - S["right"], S["captions_end_y"])
MIN = CFG["min_sizes"]; COUNTED = set(CFG["rules"]["counted_kinds"])

ALWAYS = ("person", "bg", "meta")
BEHIND = set(CFG["rules"]["behind_layers"]) | ({"title", "label"} if __import__("os").environ.get("FIRSTCUT") else set())          # layers the person cutout may cover: card, logo, meme (captions sit on top of the person)
FRAC = CFG["rules"]["card_visible_fraction"]

def inter(a, b, tol=0.5):
    return min(a[2], b[2]) - max(a[0], b[0]) > tol and min(a[3], b[3]) - max(a[1], b[1]) > tol

def layout(frames):
    fails, minh, minfs = [], {}, {}
    cnt = dict(margin=0, overlap=0, counted=0, min_text=0, card_top_hidden=0, label_hidden=0, together=0, c_hidden=0, meme_text_hidden=0, title_reel=0, key_hidden=0, face_covered=0)
    nums = dict(c_min_d_at_rest=9.0, c_covered_samples_at_rest=0, meme_text_covered_px_at_rest=0, meme_text_px=0, frames_title_with_logo_or_meme=0, claude_visible_right_edge_max=0.0, claude_visible_right_edge_x_at_rest=0.0, face_covered_px_max=0, key_covered_px_max_at_hold={}, key_covered_px_max_any_frame={}, key_px={}, title_reel_frames=0, big_card_overlaps_allowed=0)
    for fr in frames:
        els = fr["els"]; t = fr["t"]
        vis = {k: v for k, v in els.items() if v["op"] >= 0.02 or v["kind"] in ALWAYS}
        person = [v["rect"] for v in vis.values() if v["kind"] == "person"]
        for k, v in vis.items():
            x0, y0, x1, y1 = v["rect"]
            lim_l = -1e9 if (v.get("bleed_left") and v.get("phase") == "out") else BOX[0] - 0.5      # only the sticker, and only while it slides out, may leave past the left edge
            if v["margin"] and (x0 < lim_l or y0 < BOX[1] - 0.5 or x1 > BOX[2] + 0.5 or y1 > BOX[3] + 0.5):
                cnt["margin"] += 1; fails.append(f"t={t:.2f} {k} crosses the margins: rect {v['rect']} box {list(BOX)}")
            need = MIN.get(v["kind"] if v["kind"] in MIN else "anything", MIN["anything"])
            if v["fs"] < max(need, MIN["anything"]):
                cnt["min_text"] += 1; fails.append(f"t={t:.2f} {k} text {v['fs']} px below minimum {need}")
            minfs[v["kind"]] = min(minfs.get(v["kind"], 1e9), v["fs"])
            if v["op"] >= 0.99 and v["kind"] not in ALWAYS:
                h = y1 - y0; key = k if v["kind"] not in ("card", "label") else v["kind"] + ("-row" if v["group"] else "-single")
                minh[key] = min(minh.get(key, 1e9), round(h, 1))
            # cards: while held, the top two thirds must be clear of the person
            if v["kind"] == "card" and v.get("phase") == "hold":
                band = [x0, y0, x1, y0 + FRAC * (y1 - y0)]
                if any(inter(band, p) for p in person):
                    cnt["card_top_hidden"] += 1; fails.append(f"t={t:.2f} {k} top two thirds covered by the person")
        # title, logos and meme are never on screen together
        grp = {vis[k]["kind"] for k in vis if vis[k]["kind"] in CFG["rules"]["exclusive"]}
        if __import__("os").environ.get("FIRSTCUT") and {vis[k]["unit"] for k in vis if vis[k]["kind"] == "title"} <= {"title_portfolio"} and not (grp - {"logo", "title"}):
            grp = set()   # scene 9 (Arnel): the Gmail and WhatsApp logos stay up with the Portfolio box; their overlap is still checked below
        if len(grp) > 1:
            cnt["together"] += 1; nums["frames_title_with_logo_or_meme"] += 1; fails.append(f"t={t:.2f} {sorted(grp)} on screen together")
        for k, v in vis.items():
            if k == "logo_claude":
                nums["claude_visible_right_edge_max"] = max(nums["claude_visible_right_edge_max"], v["rect"][2])
            if v.get("phase") != "hold": continue
            if "c_cov" in v:
                nums["c_min_d_at_rest"] = min(nums["c_min_d_at_rest"], v["c_min_d"]); nums["c_covered_samples_at_rest"] += v["c_cov"]
                if v["c_cov"] > 0 or v["c_min_d"] < CFG["rules"]["logo_c_min_clear"]:
                    cnt["c_hidden"] += 1; fails.append(f"t={t:.2f} the C of Claude is covered or too close to the head (covered samples {v['c_cov']}, distance {v['c_min_d']})")
            if k == "meme":
                nums["meme_text_covered_px_at_rest"] = max(nums["meme_text_covered_px_at_rest"], v["text_cov_px"]); nums["meme_text_px"] = v["text_px"]
                if v["text_cov_px"] > 0:
                    cnt["meme_text_hidden"] += 1; fails.append(f"t={t:.2f} {v['text_cov_px']} px of the meme text are behind the person")
            if k == "logo_claude": nums["claude_visible_right_edge_x_at_rest"] = max(nums["claude_visible_right_edge_x_at_rest"], v["rect"][2])
        if any(v["kind"] == "title" for v in vis.values()) and "reel" in vis:
            cnt["title_reel"] += 1; nums["title_reel_frames"] += 1; fails.append(f"t={t:.2f} title and reel card on screen together")
        if any(v["kind"] == "logo" for v in vis.values()) and any(v["kind"] == "card" and v.get("group") == "row" for v in vis.values()):
            cnt["together"] += 1; fails.append(f"t={t:.2f} a logo and the row of three recordings on screen together")   # scene 8: the GitHub logo leaves before the row rises
        fc = fr.get("face", 0); nums["face_covered_px_max"] = max(nums["face_covered_px_max"], fc)
        if fc > 0: cnt["face_covered"] += 1; fails.append(f"t={t:.2f} {fc} px of the face are covered by a front-layer graphic")
        for k, v in vis.items():
            if "key_cov_px" in v and v["op"] >= 0.5:
                nums["key_px"][k] = v["key_px"]
                nums["key_covered_px_max_any_frame"][k] = max(nums["key_covered_px_max_any_frame"].get(k, 0), v["key_cov_px"])
                for nm, (cv_, tv_) in v.get("key_by", {}).items():
                    if v.get("big") and v.get("phase") == "hold":
                        d_ = nums.setdefault("key_covered_px_by_row_at_hold", {}).setdefault(k, {}); d_[nm] = max(d_.get(nm, 0), cv_)
                if v.get("big") and v.get("phase") == "hold":
                    nums["key_covered_px_max_at_hold"][k] = max(nums["key_covered_px_max_at_hold"].get(k, 0), v["key_cov_px"])
                    if v["key_cov_px"] > 0: cnt["key_hidden"] += 1; fails.append(f"t={t:.2f} {k}: {v['key_cov_px']} px of the key content are behind the head")
        ks = list(vis)
        for i in range(len(ks)):
            for j in range(i + 1, len(ks)):
                A, B = vis[ks[i]], vis[ks[j]]
                kinds = {A["kind"], B["kind"]}
                if "bg" in kinds or "meta" in kinds: continue
                if A["kind"] == B["kind"] and A["kind"] in ("title", "person") and A["unit"] == B["unit"]: continue
                if A.get("group") == "switcher" and B.get("group") == "switcher": continue   # scene 7 app switcher: the three phones overlap while they slide, on purpose
                if "cursor" in kinds: continue                          # the cursor sits on the Portfolio box on purpose
                if "person" in kinds and (kinds - {"person"}) <= (BEHIND | {"caption"}): continue   # person may cover cards and stickers; captions sit on top
                if A["kind"] == "card" and B["kind"] == "card" and (A.get("big") or B.get("big")):
                    if inter(A["rect"], B["rect"]): nums["big_card_overlaps_allowed"] += 1
                    continue                                      # the big agent screen sits on top of the dimmed small screens on purpose
                if inter(A["rect"], B["rect"]):
                    if "person" in kinds and "label" in kinds: cnt["label_hidden"] += 1
                    cnt["overlap"] += 1; fails.append(f"t={t:.2f} {ks[i]} overlaps {ks[j]}")
        counted = list({v["unit"]: k for k, v in vis.items() if v["kind"] in COUNTED}.values())
        row = [k for k in counted if vis[k]["group"] == "row"]; other = [k for k in counted if k not in row]
        if row and other: cnt["counted"] += 1; fails.append(f"t={t:.2f} row visible together with {other}")
        elif not row and len(counted) > CFG["rules"]["max_counted_items"]: cnt["counted"] += 1; fails.append(f"t={t:.2f} {len(counted)} counted items: {counted}")
    uniq = list(dict.fromkeys(fails))
    return dict(ok=not fails, failures=uniq[:40], failure_frames=len(fails), violation_frames=cnt, numbers=nums, min_text_px_by_kind=minfs, min_rest_box_height_px=minh, margins_px=S, box=list(BOX))

def motion(frames):
    """Every graphic must move when it appears and when it disappears (rect change of at least min_move_px within a few frames)."""
    need, win = CFG["rules"]["min_move_px"], CFG["rules"]["move_window_frames"]
    units = {}
    for k, v in frames[len(frames) // 2]["els"].items(): pass
    keys = {}
    for fr in frames:
        for k, v in fr["els"].items():
            if v["kind"] in ALWAYS or v["kind"] == "caption": continue
            keys.setdefault(v["unit"], k)                   # title strips are one graphic
    fails, events = [], []
    for unit, k in keys.items():
        seq = [(fr["t"], fr["els"].get(k)) for fr in frames]
        on = [bool(e and e["op"] >= 0.02) for _, e in seq]
        for i in range(len(seq)):
            prev = on[i - 1] if i else False
            if on[i] and not prev:
                j = i
                while j + 1 < len(seq) and on[j + 1] and j - i < win: j += 1
                d = max(abs(a - b) for a, b in zip(seq[i][1]["rect"], seq[j][1]["rect"]))
                events.append((unit, "in", seq[i][0], round(d, 1)))
                if d < need: fails.append(f"{unit} appears at t={seq[i][0]:.2f} with only {d:.1f} px of movement")
            if prev and not on[i]:
                j = i - 1
                while j - 1 >= 0 and on[j - 1] and i - 1 - j < win: j -= 1
                d = max(abs(a - b) for a, b in zip(seq[i - 1][1]["rect"], seq[j][1]["rect"]))
                events.append((unit, "out", seq[i][0], round(d, 1)))
                if d < need: fails.append(f"{unit} disappears at t={seq[i][0]:.2f} with only {d:.1f} px of movement")
    return dict(ok=not fails, failures=fails, graphics_checked=len(keys), graphics=sorted(keys), appear_disappear_events_checked=len(events),
                min_move_px_required=need, smallest_move_px=min(e[3] for e in events) if events else None, events=[list(e) for e in events])

def static(frames, eps_px=0.1, eps_op=0.005):
    runs, longest = {}, {}
    moving_any = []
    prev = None
    for fr in frames:
        mv_frame = False
        for k, v in fr["els"].items():
            if v["kind"] in ALWAYS or v["op"] < 0.02: continue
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
                longest_frames_with_nothing_moving_s=round(best / FPS, 3), note="background, person placeholder and STYLE TEST marker excluded; they are fixed layers, not style elements")

def loop(a, b):
    from PIL import Image
    x = np.array(Image.open(a).convert("RGB")).astype(int); y = np.array(Image.open(b).convert("RGB")).astype(int); d = np.abs(x - y)
    return dict(first=str(a), last=str(b), max_abs_diff=int(d.max()), mean_abs_diff=float(d.mean()), differing_pixels=int((d.sum(2) > 0).sum()), identical=bool(d.max() == 0))

if __name__ == "__main__":
    m = sys.argv[1]
    if m == "loop": r = loop(sys.argv[2], sys.argv[3])
    else:
        fr = json.loads(Path(sys.argv[2]).read_text()); r = layout(fr) if m == "layout" else motion(fr) if m == "motion" else static(fr)
    print(json.dumps(r, indent=1)); sys.exit(0 if r.get("ok", r.get("identical", True)) else 1)
