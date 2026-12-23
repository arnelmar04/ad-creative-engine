#!/usr/bin/env python3
"""v4 Phase 1 review sheet: one still per tile, composited with the real avatar and matte (avatar < screens/logos/meme < avatar through the matte < titles, capsules, timeline, captions).
Writes review/v5-phase1-sheet.png, review/v4-phase1-checks.json and review/v4-guesses.json."""
import json, subprocess, sys
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
import numpy as np, cv2
sys.path.insert(0, str(Path(__file__).resolve().parent)); import v4_comp as C
ROOT = Path(__file__).resolve().parents[3]; O = ROOT / ".build/v4"; R = REVIEW; P = WORK
V = json.loads((P / "v4.json").read_text()); T = V["T"]; d = O / "stills"; d.mkdir(exist_ok=True)
T3 = T["s3_A"]; tiles = [("2a screen rising", 5.0, ""), ("2a shrink starts (with)", T["s2_shrink"] + 0.05, ""), ("2a shrunk, logo pops", 6.3, ""), ("2a logo hold", 7.5, "gap 145 px"), ("2a Claude Code grown", 8.9, "gap 30 px"), ("2a last frame", 9.15, ""),
 ("2b numbers in", T3["n"][2] + 0.1, ""), ("2b hold", T3["n"][2] + 0.6, "x 690 (spec 720)"), ("2b fade out", T3["out"] + 0.12, ""), ("2b ring", T["s3_B"]["ring"] + 0.2, ""), ("2b tick + label", T["s3_B"]["tick"] + 0.25, ""), ("2b into next clip", T["s3_B"]["out"] - 0.02, ""),
 ("5 lift starts", T["s5_card"] + 0.08, ""), ("5 rising", T["s5_card"] + 0.2, ""), ("5 peak 0.35 s", T["s5_card"] + 0.35, ""), ("5 settled hold", T["s5_card"] + 1.0, ""), ("5 sinking", T["s5_card_out"] + 0.12, ""), ("5 gone", T["s5_card_out"] + 0.3, ""),
 ("6 kicker", T["s6_items"][0] - 0.2, ""), ("6 item 1", T["s6_items"][0] + 0.25, ""), ("6 items 1-3", T["s6_items"][2] + 0.4, ""), ("6 ring drawing", T["s6_ring"] + 0.5, ""), ("6 ring closes", T["s6_ring_close"] + 0.05, ""), ("6 hold, kicker 2", T["s6_kicker2"] + 0.5, ""),
 ("caption: prompts for", 7.95, "was 3 words"), ("caption: Contact me", 40.95, "split"), ("caption: WhatsApp or", 42.75, "split")]
ts = [round(t, 2) for _, t, _ in tiles]
r = subprocess.run(["node", str(Path(__file__).parent / "v4_render.mjs"), "stills", str(d), ",".join(map(str, ts))], capture_output=True, text=True, cwd=ROOT); print(r.stderr[-400:])
ims = []
for (name, t, note), tt in zip(tiles, ts):
    im = cv2.resize(C.composite(tt, d), (360, 640), interpolation=cv2.INTER_AREA); cv2.rectangle(im, (0, 0), (360, 44), (12, 12, 14), -1)
    cv2.putText(im, f"{name} {tt:.2f}s", (6, 18), 0, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
    if note: cv2.putText(im, note, (6, 38), 0, 0.45, (80, 160, 255), 1, cv2.LINE_AA)
    ims.append(im)
cols = 6
while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
cv2.imwrite(str(R / "v5-phase1-sheet.png"), np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]))
print("sheet", len(tiles), "tiles")
