#!/usr/bin/env python3
"""v4 screens: the KEY part of each phone recording, cropped with the spec crop boxes (source frame 1170 x 2532) and scaled to cover the 841 x 564 screen glass.
Frames (jpg, 30 fps) go to .build/v4/screens/<name>/NNNN.jpg. Recordings stay untouched and are never committed."""
import json, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; REC = ROOT / "projects/creator-reel-sample/assets/recordings"; OUT = ROOT / ".build/v4/screens"
GW, GH = 841, 564
SCR = {  # name: (file, start, end, crop x0,y0,x1,y1)
 "plan":         ("ScreenRecording_12-22-2026_5-02-50PM_1.MP4", 5.5, 10.0, (0, 330, 1170, 1130)),
 "agent1":       ("ScreenRecording_12-22-2026_4-56-45PM_1.MOV", 0.0, None, (0, 400, 1170, 1200)),
 "agent2":       ("ScreenRecording_12-22-2026_4-46-38PM_1.MOV", 3.5, 6.7, (0, 620, 1170, 1420)),
 "agent3":       ("ScreenRecording_12-22-2026_4-49-38PM_1.MOV", 0.0, None, (0, 960, 1170, 1760)),
 "repo-commits": ("repo-commits.mp4", 2.0, 6.0, (0, 380, 1170, 1180)),
 "repo-diff":    ("repo-diff.mp4", 2.0, 6.0, (0, 560, 1170, 1360)),
 "repo-render":  ("repo-render.mp4", 1.0, 5.0, (0, 330, 1170, 1130)),
}
info = {}
for name, (f, ss, to, (x0, y0, x1, y1)) in SCR.items():
    d = OUT / name; d.mkdir(parents=True, exist_ok=True)
    for o in d.glob("*.jpg"): o.unlink()
    cmd = ["ffmpeg", "-v", "error", "-y"] + (["-ss", str(ss)] if ss else []) + (["-to", str(to)] if to else []) + ["-i", str(REC / f), "-an", "-vf", f"fps=30,crop={x1 - x0}:{y1 - y0}:{x0}:{y0},scale={GW}:-2:flags=lanczos,crop={GW}:{GH}", "-frames:v", "150", "-q:v", "2", str(d / "%04d.jpg")]
    subprocess.run(cmd, check=True); n = len(list(d.glob("*.jpg"))); info[name] = dict(frames=n, crop=[x0, y0, x1, y1], scale=round(GW / (x1 - x0), 4)); print(name, info[name])
(ROOT / ".build/v4/screens.json").write_text(json.dumps(info))
