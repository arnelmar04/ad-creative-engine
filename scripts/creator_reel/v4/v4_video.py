#!/usr/bin/env python3
"""v4 picture: processed lossless copies of the avatar video (originals untouched), same window as the audio, speed 1, 30 fps nearest frame, FFV1, 720x1280."""
import json, subprocess
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
ROOT = Path(__file__).resolve().parents[3]; CL = PRJ_DIR / "assets/avatar-clips"; V = ROOT / ".build/v4/video"; V.mkdir(parents=True, exist_ok=True); R = REVIEW
LINES = PLAN["lines"]
rep = json.loads((R / "v4-cuts-report.json").read_text())
for n, f in ((l["n"], CL / l["clip"]) for l in LINES):
    a = rep[str(n)]; ss, to = a["trim"]["start_s"], a["trim"]["end_s"]
    vf = f"trim=start={ss}:end={to},setpts=PTS-STARTPTS,fps=30:round=near,tpad=stop_mode=clone:stop_duration=1,trim=end_frame={a['output_frames_30fps']}"
    out = V / f"clip{n}.mkv"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-an", "-vf", vf, "-c:v", "ffv1", "-pix_fmt", "yuv420p", str(out)], check=True)
    nb = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.strip())
    a["video_frames"] = nb; a["video_minus_audio_s"] = round(nb / 30 - a["output_duration_s"], 4); print(n, nb, a["video_minus_audio_s"])
(R / "v4-cuts-report.json").write_text(json.dumps(rep, indent=1))
