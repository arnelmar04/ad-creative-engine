#!/usr/bin/env python3
"""v4 cut quality: at every cut compare the last frame of a clip with the first frame of the next (avatar pixels are never changed).
Per cut: head shift (nose tip, px at 1080 wide), mouth opening (inner lip gap / face height, in %) at the end of the clip and at the start of the next, full-frame mean abs diff.
Flag: head shift > 9 px, or mouth opening change > 3 points, or mean diff > 6. Also reports how every clip ENDS (mouth open?)."""
import json, subprocess
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
import numpy as np, cv2, mediapipe as mp
from mediapipe.tasks import python as mt
from mediapipe.tasks.python import vision
ROOT = Path(__file__).resolve().parents[3]; O = ROOT / ".build/v4"; R = REVIEW; A = ROOT / ".build/avatar"
FL = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mt.BaseOptions(model_asset_path=str(A / "face.task")), running_mode=vision.RunningMode.IMAGE, num_faces=1))
rep = json.loads((R / "v4-cuts-report.json").read_text())
def grab(n, k):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(O / f"video/clip{n}.mkv"), "-vf", f"select=eq(n\\,{k})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(1280, 720, 3)
def face(fr):
    ff = FL.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
    if not ff.face_landmarks: return None
    L = ff.face_landmarks[0]; h = abs(L[152].y - L[10].y) * 1280; return dict(nose=(L[1].x * 1080, L[1].y * 1920), mouth=round(100 * abs(L[14].y - L[13].y) * 1280 / h, 2))
ends = {}; cuts = []
for n in range(1, 10):
    nf = rep[str(n)]["video_frames"]; e = face(grab(n, nf - 1)); s = face(grab(n, 0)); ends[n] = (e, s)
    rep[str(n)]["mouth_open_at_clip_end_pct"] = e["mouth"] if e else None; rep[str(n)]["mouth_open_at_clip_start_pct"] = s["mouth"] if s else None
for n in range(1, 9):
    a, b = ends[n][0], ends[n + 1][1]; fa, fb = grab(n, rep[str(n)]["video_frames"] - 1), grab(n + 1, 0)
    sh = float(np.hypot(a["nose"][0] - b["nose"][0], a["nose"][1] - b["nose"][1])); md = float(np.abs(fa.astype(int) - fb.astype(int)).mean()); dm = abs(a["mouth"] - b["mouth"])
    cuts.append(dict(cut=n, head_shift_px=round(sh, 1), mouth_end_pct=a["mouth"], mouth_next_start_pct=b["mouth"], mouth_change_points=round(dm, 2), full_frame_mean_diff=round(md, 2), flagged=bool(sh > 9 or dm > 3 or md > 6), why=[w for w, c in (("head shift", sh > 9), ("mouth change", dm > 3), ("picture diff", md > 6)) if c]))
(R / "v4-cuts-report.json").write_text(json.dumps(rep, indent=1)); (R / "v4-cutjump.json").write_text(json.dumps(cuts, indent=1))
for c in cuts: print(c)
print({n: ends[n][0]["mouth"] for n in ends})
