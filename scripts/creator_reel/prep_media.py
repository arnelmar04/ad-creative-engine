#!/usr/bin/env python3
"""Crops and trims the phone recordings for the creator reel, mutes them, and extracts the frames the renderer shows.
Recordings in projects/creator-reel-sample/assets/recordings/ stay untouched; results go to assets/processed/ (muted mp4) and .build/creator-reel-sample/frames/ (jpg).
Crop: top 130 px (red recording pill, clock, signal) off every phone recording; reel playing keeps its black bands (real phone display), only the status bar is cropped (1170x2402 at y 130)."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; P = ROOT / "projects/creator-reel-sample"; A = P / "assets"
REC = A / "recordings"; OUT = A / "processed"; FR = ROOT / ".build/creator-reel-sample/frames"
OUT.mkdir(parents=True, exist_ok=True); FR.mkdir(parents=True, exist_ok=True)
STATUS = 130
# name, file, trim start, trim end (None = whole file), crop filter
CLIPS = [
 ("agent1-typing",    "ScreenRecording_12-22-2026_4-56-45PM_1.MOV", 0.0, None, f"crop=1170:{2532-STATUS}:0:{STATUS}"),
 ("agent2-searching", "ScreenRecording_12-22-2026_4-46-38PM_1.MOV", 3.5, 6.7,  f"crop=1170:{2532-STATUS}:0:{STATUS}"),
 ("agent3-results",   "ScreenRecording_12-22-2026_4-49-38PM_1.MOV", 0.0, None, f"crop=1170:{2532-STATUS}:0:{STATUS}"),
 ("plan-file",        "ScreenRecording_12-22-2026_5-02-50PM_1.MP4", 5.5, 10.0, f"crop=1170:{2532-STATUS}:0:{STATUS}"),
 ("repo-commits",     "repo-commits.mp4", 2.0, 6.0, f"crop=1170:{2532-STATUS}:0:{STATUS}"),
 ("repo-diff",        "repo-diff.mp4",    2.0, 6.0, f"crop=1170:{2532-STATUS}:0:{STATUS}"),
 ("repo-render",      "repo-render.mp4",  1.0, 5.0, f"crop=1170:{2532-STATUS}:0:{STATUS}"),
 ("reel-playing",     "ScreenRecording_12-22-2026_5-05-00PM_1.MOV", 3.0, 7.0,  "crop=1170:2402:0:130"),
]
def run(*a): 
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f"FAILED {a}\n{r.stderr}")
    return r
info = {}
for name, f, ss, to, crop in CLIPS:
    src = REC / f
    if not src.exists(): raise SystemExit(f"missing recording {src}")
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if ss: cmd += ["-ss", ss]
    if to: cmd += ["-to", to]
    cmd += ["-i", src, "-an", "-vf", f"{crop},fps=30,scale=584:-2", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT / f"{name}.mp4"]
    run(*cmd)
    d = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", OUT / f"{name}.mp4").stdout)
    wh = run("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", OUT / f"{name}.mp4").stdout.strip()
    fd = FR / name; fd.mkdir(exist_ok=True)
    for old in fd.glob("*.jpg"): old.unlink()
    run("ffmpeg", "-v", "error", "-y", "-i", OUT / f"{name}.mp4", "-frames:v", "200", "-vf", "scale=420:-2", "-q:v", "3", fd / "%04d.jpg")
    info[name] = dict(seconds=round(d, 3), size=wh, audio=False, frames_extracted=len(list(fd.glob("*.jpg"))))
    print(name, info[name])
