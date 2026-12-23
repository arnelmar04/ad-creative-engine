#!/usr/bin/env python3
"""v4 screens: the KEY part of each phone recording, cropped with the spec crop boxes (source frame 1170 x 2532) and scaled to cover the 841 x 564 screen glass.
Frames (jpg, 30 fps) go to .build/v4/screens/<name>/NNNN.jpg. Recordings stay untouched and are never committed."""
import json, subprocess
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
ROOT = Path(__file__).resolve().parents[3]; REC = PRJ_DIR / "assets/recordings"; OUT = ROOT / ".build/v4/screens"
GW, GH = PLAN["screen_glass"]
SCR = {k: (v["file"], v["start"], v["end"], tuple(v["crop"])) for k, v in PLAN["screens"].items()}   # name: (file, start, end, crop x0,y0,x1,y1), from plan.json
info = {}
for name, (f, ss, to, (x0, y0, x1, y1)) in SCR.items():
    d = OUT / name; d.mkdir(parents=True, exist_ok=True)
    for o in d.glob("*.jpg"): o.unlink()
    cmd = ["ffmpeg", "-v", "error", "-y"] + (["-ss", str(ss)] if ss else []) + (["-to", str(to)] if to else []) + ["-i", str(REC / f), "-an", "-vf", f"fps=30,crop={x1 - x0}:{y1 - y0}:{x0}:{y0},scale={GW}:-2:flags=lanczos,crop={GW}:{GH}", "-frames:v", "150", "-q:v", "2", str(d / "%04d.jpg")]
    subprocess.run(cmd, check=True); n = len(list(d.glob("*.jpg"))); info[name] = dict(frames=n, crop=[x0, y0, x1, y1], scale=round(GW / (x1 - x0), 4)); print(name, info[name])
(ROOT / ".build/v4/screens.json").write_text(json.dumps(info))
