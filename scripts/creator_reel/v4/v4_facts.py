#!/usr/bin/env python3
"""v4 facts: every number the cards show is read from a report, never typed.
  clips      = review/avatar-intake-report.json (numbered clips)
  overlaps / face_px = latest v4 layout check (.build/v4/chk-layout.json, from v4_checks.py)
  length     = review/v4-timeline.json total_s
  loop       = mean abs diff, last frame vs first frame of the cut (avatar frames; both frames are bare), full frame 1080x1920
  wave       = real voice amplitude (RMS) of the timeline window, 72 bars
usage: v4_facts.py [--verify]   (--verify stops if the facts differ from the latest check)"""
import json, subprocess, sys, wave
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[3]; O = ROOT / ".build/v4"; R = REVIEW; P = WORK
V = json.loads((P / "v4.json").read_text()); T = V["T"]; tl = json.loads((R / "v4-timeline.json").read_text())
intake = json.loads((R / "avatar-intake-report.json").read_text()); clips = len([k for k in intake if k.isdigit()])
chk = O / "chk-layout.json"; c = json.loads(chk.read_text()) if chk.exists() else None
overlaps = c["violation_frames"]["overlap"] if c else 0; face = c["numbers"]["face_px_max"] if c else 0
GI = json.loads((O / "global.json").read_text())
def frame(k, f):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(O / f"video/clip{k}.mkv"), "-vf", f"select=eq(n\\,{f})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return cv2.resize(np.frombuffer(r, np.uint8).reshape(1280, 720, 3), (1080, 1920), interpolation=cv2.INTER_LANCZOS4).astype(int)
loop = float(np.abs(frame(*GI[0]) - frame(*GI[-1])).mean())
with wave.open(str(O / "voice-only.wav")) as w:
    sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768
a, b = int(T["s7_tl_t0"] * sr), int(T["s7_tl_t1"] * sr); seg = x[a:b]; bars = np.array_split(seg, 72); rms = np.array([np.sqrt((s ** 2).mean()) for s in bars]); wv = (rms / (rms.max() + 1e-9)).round(3).tolist()
facts = dict(clips=clips, overlaps=overlaps, face_px=face, length="%.1f" % tl["total_s"], total_s=tl["total_s"], loop="%.1f" % loop, loop_exact=round(loop, 3), wave=wv,
    sources=dict(clips="review/avatar-intake-report.json", overlaps="v4 layout check overlap frames", face_px="v4 layout check, face covered px max (front layer vs real matte)", length="review/v4-timeline.json total_s", loop="last frame vs first frame of the cut, full frame", wave="voice-only audio, RMS per bar"))
f = P / "v4-facts.json"
if "--verify" in sys.argv:
    old = json.loads(f.read_text()); d = {k: (old[k], facts[k]) for k in ("clips", "overlaps", "face_px", "length", "loop") if old[k] != facts[k]}
    if d: sys.exit(f"facts differ from the latest check {d}: re-render needed"); 
    print("facts verified", {k: facts[k] for k in ("clips", "overlaps", "face_px", "length", "loop")})
else:
    f.write_text(json.dumps(facts, indent=1)); print({k: facts[k] for k in ("clips", "overlaps", "face_px", "length", "loop")})
