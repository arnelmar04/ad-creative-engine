#!/usr/bin/env python3
"""Per-frame matte of the person for the processed avatar clips (720x1280, 30 fps). Person = MediaPipe selfie segmenter, edge-refined with a guided filter on the frame,
united with the face-mesh hull (head, glasses) and the static foreground (microphone, stand, boom arm, laptop lid). Avatar pixels are never touched.
Writes .build/firstcut/matte/clipN.mkv (gray, lossless), .build/firstcut/matte/clipN-lo.npy (270x480 for the layout checks), review/cutout-metrics.json."""
import json, subprocess, sys
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
import numpy as np, cv2
import mediapipe as mp
from mediapipe.tasks import python as mt
from mediapipe.tasks.python import vision
ROOT = Path(__file__).resolve().parents[3]; O = ROOT / ".build/v4"; (O / "matte").mkdir(parents=True, exist_ok=True); A = ROOT / ".build/avatar"; R = REVIEW
SG = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=mt.BaseOptions(model_asset_path=str(A / "seg.tflite")), running_mode=vision.RunningMode.IMAGE, output_category_mask=False, output_confidence_masks=True))
FL = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mt.BaseOptions(model_asset_path=str(A / "face.task")), running_mode=vision.RunningMode.IMAGE, num_faces=1))
STATIC = cv2.imread(str(O / "static-mask.png"), 0)
def gf(I, p, r, eps):
    m = lambda x: cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1)); mI, mp_ = m(I), m(p); cov = m(I * p) - mI * mp_; var = m(I * I) - mI * mI
    a = cov / (var + eps); b = mp_ - a * mI; return m(a) * I + m(b)
def frames(n):
    f = O / f"video/clip{n}.mkv"; p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(f), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    sz = 1280 * 720 * 3
    while True:
        b = p.stdout.read(sz)
        if len(b) < sz: break
        yield np.frombuffer(b, np.uint8).reshape(1280, 720, 3).copy()
def matte(fr, aux=False):
    rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB); im = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    c = np.squeeze(SG.segment(im).confidence_masks[0].numpy_view()).astype(np.float32); c = cv2.resize(c, (720, 1280)) if c.shape != (1280, 720) else c
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; a = np.clip(gf(g, c, 7, 1e-3), 0, 1); a = np.clip((a - 0.4) / 0.25, 0, 1)
    ff = FL.detect(im); hull = np.zeros((1280, 720), np.float32)
    if ff.face_landmarks:
        pts = np.array([[p.x * 720, p.y * 1280] for p in ff.face_landmarks[0]], np.float32); cv2.fillConvexPoly(hull, cv2.convexHull(pts).astype(np.int32), 1.0)
    out = np.maximum.reduce([a, hull, STATIC.astype(np.float32) / 255])
    return (out * 255 + 0.5).astype(np.uint8), (c, hull)
def holes(m):
    b = (m > 127).astype(np.uint8); ff = b.copy(); h, w = b.shape; mask = np.zeros((h + 2, w + 2), np.uint8); cv2.floodFill(ff, mask, (0, 0), 2)   # background reachable from the corner
    return int(((ff == 0)).sum())          # background-valued pixels not reachable from outside = holes inside the person
def main():
    ns = [int(a) for a in sys.argv[1:]] or list(range(1, 10)); rep = {}
    for n in ns:
        out = O / f"matte/clip{n}.mkv"; ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "720x1280", "-r", "30", "-i", "-", "-c:v", "ffv1", str(out)], stdin=subprocess.PIPE)
        prev = None; flick = []; area = []; hol = []; lo = []; hl = []; leak = []; hole_seg = []
        for fr in frames(n):
            m, (c, hull) = matte(fr); ff.stdin.write(m.tobytes()); b = m > 127; area.append(int(b.sum())); hol.append(holes(m))
            lo.append(cv2.resize(m, (270, 480), interpolation=cv2.INTER_AREA) > 127); hl.append(cv2.resize(hull, (270, 480), interpolation=cv2.INTER_AREA) > 0.5)
            if prev is not None: flick.append(1 - float((b & prev).sum() / max(1, (b | prev).sum())))
            prev = b; st = STATIC > 127
            leak.append(int((b & (c < 0.1) & ~st & (hull < 0.5)).sum())); hole_seg.append(int((~b & (c > 0.9)).sum()))
        ff.stdin.close(); ff.wait(); np.save(O / f"matte/clip{n}-lo.npy", np.packbits(np.array(lo), axis=-1)); np.save(O / f"matte/clip{n}-face-lo.npy", np.packbits(np.array(hl), axis=-1))
        rep[n] = dict(frames=len(area), area_px_min=min(area), area_px_max=max(area), flicker_one_minus_iou_mean=round(float(np.mean(flick)), 5), flicker_max=round(float(np.max(flick)), 5), frames_with_holes=int(sum(1 for h in hol if h > 0)), hole_px_max=int(max(hol)),
                      matte_where_segmenter_says_background_px_max=int(max(leak)), segmenter_person_missing_from_matte_px_max=int(max(hole_seg)))
        print(n, rep[n], file=sys.stderr)
    (R / "v4-cutout-metrics.json").write_text(json.dumps(rep, indent=1))
main()
