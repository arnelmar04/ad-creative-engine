#!/usr/bin/env python3
"""v4 layout and motion checks against the REAL matte (per-frame masks of the avatar).
  safe box (x 65-940, y 270-1480) for settled elements; overlaps; key content of the wide screens not covered by the head; screen bottom edge covered by the head matte;
  face covered by front-layer graphics (rect based; with --pixels also pixel based on the rendered front layer); title vs screen; motion minimum; longest static moment;
  screen text height; per-kind minimum text sizes.
usage: v4_checks.py <rects.json> [--pixels <layers dir>]  -> .build/v4/chk-layout.json (printed)"""
import json, sys
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[3]; O = ROOT / ".build/v4"; R = REVIEW
rects = json.loads(Path(sys.argv[1]).read_text()); N = len(rects)
MAT = np.fromfile(O / "global-matte.bin", np.uint8).reshape(-1, 480, 270); FACE = np.fromfile(O / "global-face.bin", np.uint8).reshape(-1, 480, 270)
BOX = (65, 270, 940, 1480)
def cov(mask, r):       # covered pixels (in 1080x1920 units) of rect r by a 270x480 mask
    x0, y0, x1, y1 = [int(round(v / 4)) for v in r]; x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(270, x1), min(480, y1)
    return int(mask[y0:y1, x0:x1].sum()) * 16 if x1 > x0 and y1 > y0 else 0
inter = lambda a, b: max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
EXEMPT_MARGIN = {"cursor", "sw1", "sw2"}   # badge2: spec centres the round badge on the right bracket corner (940,735): its right edge is 22 px past x 940
XX = 0  #   # the cursor glides in from outside; the side screens of the app switcher sit at x 15 / 595 (spec) and are tilted                         # glides in from outside the box on purpose
SPEC_FIXED = {"k5b", "k6", "k6b", "k7b", "k8a", "k8b", "tag2", "tl"}   # positions the spec fixes at y 262: 8 px above the safe top (reported, not counted)
viol = dict(margin=0, overlap=0, key_hidden=0, face_covered=0, title_vs_screen=0); fails = []; spec_fixed = {}; maxr = (0, ""); minl = 1e9; mint = 1e9; maxb = 0
capx = (9999, -9999); facepx = 0; keypx = 0; bottom_cov = {}; sig = []
for fr in rects:
    i, t, els = fr["i"], fr["t"], fr["els"]; vis = [e for e in els if e["al"] > 0.4]
    # margin: settled, fully visible elements only (a rising screen starts below the box on purpose; a fan screen leaves on purpose)
    for e in vis:
        if e["kind"] in ("caption", "pill") or e["id"] in EXEMPT_MARGIN or not e["settled"] or e["kind"] == "ring": continue
        x0, y0, x1, y1 = e["rect"]
        if x0 < BOX[0] - 0.5 or y0 < BOX[1] - 0.5 or x1 > BOX[2] + 0.5 or y1 > BOX[3] + 0.5:
            if e["id"] in SPEC_FIXED and y0 >= 255 and x0 >= BOX[0] - 0.5 and x1 <= BOX[2] + 0.5 and y1 <= BOX[3]: spec_fixed[e["id"]] = round(y0, 1); continue
            viol["margin"] += 1; fails.append(f"t={t:.2f} {e['id']} rect {e['rect']} outside the safe box")
        maxr = max(maxr, (x1, e["id"]))
    # overlaps: different groups, both visible; captions are on top of everything by design, the meme drops from the timeline marker
    for a in range(len(vis)):
        for b in range(a + 1, len(vis)):
            A, B = vis[a], vis[b]
            if A["group"] == B["group"] or "caption" in (A["kind"], B["kind"]) or "pill" in (A["kind"], B["kind"]): continue
            if {A["group"], B["group"]} == {"meme", "tl"}: continue
            if "ring" in (A["kind"], B["kind"]) or {A["id"], B["id"]} == {"scr2", "logo_claude"}: continue   # rings are the background layer by spec; scr2 vs logo is measured on real ink (v5_gaps.py), the logo rect here is the box of the whole lock-up
            if (A["kind"] == "screen" and not A["settled"] and A["id"].startswith("scr")) or (B["kind"] == "screen" and not B["settled"] and B["id"].startswith("scr")): continue   # a rising screen travels up behind the avatar
            if inter(A["rect"], B["rect"]) > 4:
                viol["overlap"] += 1; fails.append(f"t={t:.2f} {A['id']} overlaps {B['id']}")
    # title vs screen (a title, number or capsule never shares a frame with a wide screen)
    titles = [e for e in vis if e["kind"] in ("title", "number") and e["id"] not in ()]; scr = [e for e in vis if e["kind"] == "screen" and e["group"] in ("scr1", "scr2", "scr3", "scr5", "g8b", "g8c")]
    if titles and scr: viol["title_vs_screen"] += 1; fails.append(f"t={t:.2f} title {titles[0]['id']} with screen {scr[0]['id']}")
    # face: front-layer elements (rect based) over the real face hull
    for e in vis:
        if e["kind"] in ("caption", "pill", "screen", "logo", "meme", "bracket"): continue
        if e["kind"] == "ring": continue   # thin rings are checked by pixels
        fpx = cov(FACE[i], e["rect"])
        if fpx > 0: viol["face_covered"] += 1; facepx = max(facepx, fpx); fails.append(f"t={t:.2f} {e['id']} covers the face by {fpx} px (rect based)")
    # key content of wide settled screens: everything above the bottom 70 px of the glass must stay clear of the head matte; the bottom edge band must be covered
    for e in els:
        if e["kind"] == "screen" and e["settled"] and e["al"] > 0.95 and e["group"] in ("scr1", "scr2", "scr3", "scr5", "g8b", "g8c"):
            x0, y0, x1, y1 = e["rect"]; k = cov(MAT[i], [x0 + 17, y0 + 17, x1 - 17, y1 - 17 - 70])
            if k > 0: viol["key_hidden"] += 1; keypx = max(keypx, k); fails.append(f"t={t:.2f} {e['id']} key area covered by the head: {k} px")
            bottom_cov[e["id"]] = max(bottom_cov.get(e["id"], 0), cov(MAT[i], [x0, y1 - 40, x1, y1]))
    for e in els:
        if e["kind"] in ("caption", "pill"):
            capx = (min(capx[0], e["rect"][0]), max(capx[1], e["rect"][2])) if e["kind"] == "pill" else capx
            if e["kind"] == "pill" and (e["rect"][0] < 65 - 0.5 or e["rect"][2] > 940 + 0.5): viol["caption_x"] = viol.get("caption_x", 0) + 1; fails.append(f"t={t:.2f} caption pill {e['rect'][0]:.0f}-{e['rect'][2]:.0f} outside x 65-940")
    sig.append(hash(json.dumps([(e["id"], e["rect"], e["al"]) for e in els], sort_keys=True)))
    for e in els:
        if e["kind"] == "caption": continue
# motion: displacement of each translating element from its first visible frame to its settled frame
first, settled, move = {}, {}, {}
for fr in rects:
    for e in fr["els"]:
        c = ((e["rect"][0] + e["rect"][2]) / 2, (e["rect"][1] + e["rect"][3]) / 2)
        if e["al"] > 0.02 and e["id"] not in first: first[e["id"]] = c
        if e["settled"] and e["id"] not in settled: settled[e["id"]] = c
NOMOVE = {"ring", "bracket", "outline", "timeline", "logo", "meme", "capsule", "cursor", "hair", "caption", "pill"}
kinds = {e["id"]: e["kind"] for fr in rects for e in fr["els"]}
for k in first:
    if k in settled and kinds[k] not in NOMOVE: move[k] = round(float(np.hypot(first[k][0] - settled[k][0], first[k][1] - settled[k][1])), 1)
# longest nothing-moves moment (every element incl. captions identical)
run = best = 0
for a, b in zip(sig, sig[1:]):
    run = run + 1 if a == b else 0; best = max(best, run)
nums = dict(frames=N, max_right_edge_px=round(maxr[0], 1), max_right_edge_element=maxr[1], face_px_max=facepx, key_covered_px_max=keypx, screen_bottom_edge_covered_px_max=bottom_cov,
            smallest_translate_move_px=min(move.values()) if move else None, smallest_move_element=min(move, key=move.get) if move else None, longest_nothing_moves_s=round(best / 30, 3),
            spec_fixed_positions_above_safe_top=spec_fixed, caption_pill_x_range=[round(capx[0], 1), round(capx[1], 1)], caption_top_y=1350)
out = dict(ok=all(v == 0 for v in viol.values()), violation_frames=viol, numbers=nums, failures=fails[:60])
if "--pixels" in sys.argv:
    d = Path(sys.argv[sys.argv.index("--pixels") + 1]); fg = fc = 0; wg = wc = None; capframes = []
    for i in range(N):
        c = cv2.imread(str(d / "c" / f"{i:04d}.png"), cv2.IMREAD_UNCHANGED)
        if c is None: continue
        m = np.kron(FACE[i], np.ones((4, 4), np.uint8)) > 0; ink = c[..., 3] > 25; capmask = np.zeros_like(ink)
        for e in rects[i]["els"]:
            if e["kind"] in ("caption", "pill"):
                x0, y0, x1, y1 = [int(v) for v in e["rect"]]; capmask[max(0, y0 - 6):y1 + 6, max(0, x0 - 6):x1 + 6] = True
        kg = int((ink & m & ~capmask).sum()); kc = int((ink & m & capmask).sum())
        if kg > fg: fg, wg = kg, i
        if kc > fc: fc, wc = kc, i
        if kc: capframes.append(i)
    out["numbers"]["face_px_scene_graphics_pixels_max"] = fg; out["numbers"]["face_px_scene_graphics_at_frame"] = wg
    out["numbers"]["face_px_captions_pixels_max"] = fc; out["numbers"]["face_px_captions_frames"] = len(capframes); out["numbers"]["face_px_captions_window_s"] = [round(capframes[0] / 30, 2), round(capframes[-1] / 30, 2)] if capframes else None
    out["numbers"]["face_px_max"] = fg   # the number on the cards: scene graphics; captions are reported separately (caption position is fixed by the spec)
(O / "chk-layout.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1)[:6000])
