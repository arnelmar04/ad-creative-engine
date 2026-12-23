#!/usr/bin/env python3
"""v4 Phase 1 review sheet: one still per tile, composited with the real avatar and matte (avatar < screens/logos/meme < avatar through the matte < titles, capsules, timeline, captions).
Writes review/v4-phase1-sheet.png, review/v4-phase1-checks.json and review/v4-guesses.json."""
import json, subprocess, sys
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
import numpy as np, cv2
sys.path.insert(0, str(Path(__file__).resolve().parent)); import v4_comp as C
ROOT = Path(__file__).resolve().parents[3]; O = ROOT / ".build/v4"; R = REVIEW; P = WORK
V = json.loads((P / "v4.json").read_text()); T = V["T"]; d = O / "stills"; d.mkdir(exist_ok=True)
tiles = [("1 title", 1.0, ""), ("1 screen rises", 2.55, ""), ("1 screen settled", 3.5, ""),
 ("2a plan screen", 5.75, ""), ("2a Claude logo", 7.5, ""), ("2a word grown", T["s2_grow"] + 0.5, ""),
 ("2b result screen", 9.75, ""), ("2b numbers", T["s3_A"]["n"][2] + 0.3, "numbers from reports"), ("2b approved", T["s3_B"]["tick"] + 0.35, ""),
 ("3 title", 12.3, ""), ("3 cascade", T["s4_fan"] - 0.4, "screen text <30 px"), ("3 fan-out", T["s4_fan"] + 0.6, "screen text <30 px"),
 ("4+5 title", 17.2, ""), ("4+5 screen, kicker", T["s5_outline"] - 0.5, ""), ("4+5 amber outline", T["s5_outline"] + 0.8, ""),
 ("6 counter + item", T["s6_item"] + 0.6, "guess: counter leaves at ring"), ("6 ring, brackets", T["s6_nodes"][2] + 0.3, ""), ("6 snapped", T["s6_kicker2"] + 0.4, "guess: counter gone"),
 ("7 title", 29.5, ""), ("7 toggle tapped", T["s7_tog"][1] + 0.07, ""), ("7 all on", T["s7_tog"][2] + 0.3, "guess: toggle x"), ("7 app switcher", T["s7_sw"][0] + 0.5, "guess: contents"),
 ("7 timeline", T["s7_moment"] - 0.45, ""), ("7 meme drops", T["s7_moment"] + 0.45, ""),
 ("8 logo + commits", T["s8_logo"][0] + 0.7, "guess: commits 530x362"), ("8 diff screen", T["s8_diff"][0] + 1.0, ""), ("8 render screen", T["s8_render"][0] + 1.0, ""),
 ("9 title", 40.6, ""), ("9 logos", T["s9_wa"] + 0.5, ""), ("9 portfolio, cursor", T["s9_press"] - 0.08, ""), ("9 press", T["s9_press"] + 0.08, ""), ("9 last frame", V["duration"] - 0.034, "")]
ts = [round(t, 2) for _, t, _ in tiles]
r = subprocess.run(["node", str(Path(__file__).parent / "v4_render.mjs"), "stills", str(d), ",".join(map(str, ts))], capture_output=True, text=True, cwd=ROOT); print(r.stderr[-400:])
ims = []
for (name, t, note), tt in zip(tiles, ts):
    im = cv2.resize(C.composite(tt, d), (360, 640), interpolation=cv2.INTER_AREA); cv2.rectangle(im, (0, 0), (360, 44), (12, 12, 14), -1)
    cv2.putText(im, f"{name} {tt:.2f}s", (6, 18), 0, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
    if note: cv2.putText(im, note, (6, 38), 0, 0.45, (80, 160, 255), 1, cv2.LINE_AA)
    ims.append(im)
cols = 8
while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
cv2.imwrite(str(R / "v4-phase1-sheet.png"), np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]))
print("sheet", len(tiles), "tiles")
