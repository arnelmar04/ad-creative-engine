#!/usr/bin/env python3
"""Which part of the face do caption pixels touch? For every frame where the caption layer (front layer) overlaps the face hull, compare the overlap rows with the face landmarks: lips (lowest lip point 17), chin tip (152), jaw."""
import json
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
import numpy as np, cv2, mediapipe as mp
from mediapipe.tasks import python as mt
from mediapipe.tasks.python import vision
ROOT = Path(__file__).resolve().parents[3]; O = ROOT / ".build/v4"; R = REVIEW; A = ROOT / ".build/avatar"
GI = json.loads((O / "global.json").read_text()); FACE = np.fromfile(O / "global-face.bin", np.uint8).reshape(-1, 480, 270)
FL = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mt.BaseOptions(model_asset_path=str(A / "face.task")), running_mode=vision.RunningMode.IMAGE, num_faces=1))
import subprocess
def grab(k, f):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(O / f"video/clip{k}.mkv"), "-vf", f"select=eq(n\\,{f})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout; return np.frombuffer(r, np.uint8).reshape(1280, 720, 3)
rows = []; parts = {"mouth (lips)": 0, "chin (below lips to chin tip)": 0, "jaw/neck edge below chin tip": 0, "other (above lips)": 0}
for i in range(len(GI)):
    c = cv2.imread(str(O / f"render/c/{i:04d}.png"), cv2.IMREAD_UNCHANGED); m = np.kron(FACE[i], np.ones((4, 4), np.uint8)) > 0; ov = (c[..., 3] > 25) & m
    if not ov.any(): continue
    ys, xs = np.nonzero(ov); k, f = GI[i]; ff = FL.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(grab(k, f), cv2.COLOR_BGR2RGB)))
    L = ff.face_landmarks[0]; lipb = L[17].y * 1920; lipt = L[0].y * 1920; chin = L[152].y * 1920
    y0, y1 = int(ys.min()), int(ys.max()); part = "mouth (lips)" if y0 <= lipb + 4 else ("chin (below lips to chin tip)" if y0 <= chin else "jaw/neck edge below chin tip")
    if y1 < lipt: part = "other (above lips)"
    parts[part] += 1; rows.append(dict(frame=i, t=round(i / 30, 2), px=int(ov.sum()), rows=[y0, y1], lip_top=round(lipt), lip_bottom=round(lipb), chin_tip=round(chin), part=part))
out = dict(frames=len(rows), window_s=[rows[0]["t"], rows[-1]["t"]] if rows else None, by_part=parts, max_px=max(r["px"] for r in rows) if rows else 0, per_frame=rows)
(R / "v4-caption-face.json").write_text(json.dumps(out, indent=1)); print({k: v for k, v in out.items() if k != "per_frame"}); print(rows[:3], rows[-2:])
