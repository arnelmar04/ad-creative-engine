#!/usr/bin/env python3
"""Avatar intake, picture part (measure only). Reads the nine clips (never modified), writes JSON to stdout and stills to .build/avatar/stills/.
Face landmarks and person mask come from MediaPipe models (face_landmarker, selfie_segmenter) kept in .build/avatar/."""
import json, sys, glob
from pathlib import Path
import numpy as np, cv2
import mediapipe as mp
from mediapipe.tasks import python as mt
from mediapipe.tasks.python import vision
ROOT = Path(__file__).resolve().parents[2]; CL = ROOT / "projects/creator-reel-sample/assets/avatar-clips"; B = ROOT / ".build/avatar"; ST = B / "stills"; ST.mkdir(exist_ok=True)
PRE = {1: "ea1a4b72", 2: "ac4ef5af", 3: "f0874a92", 4: "3a1df545", 5: "7653202a", 6: "fc6d11ce", 7: "9b254350", 8: "c5cf4ca4", 9: "b98bb671"}
AU = json.loads((B / "audio.json").read_text())
FL = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mt.BaseOptions(model_asset_path=str(B / "face.task")), running_mode=vision.RunningMode.IMAGE, num_faces=3))
SG = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=mt.BaseOptions(model_asset_path=str(B / "seg.tflite")), running_mode=vision.RunningMode.IMAGE, output_category_mask=True))
def mpimg(fr): return mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
def frames(f):
    cap = cv2.VideoCapture(str(f)); fps = cap.get(cv2.CAP_PROP_FPS); out = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        out.append(fr)
    return out, fps
def lm(fr):
    r = FL.detect(mpimg(fr)); H, W = fr.shape[:2]
    faces = [np.array([[p.x * W, p.y * H] for p in f]) for f in r.face_landmarks]
    return faces
def head_top(fr, face):
    m = np.squeeze(SG.segment(mpimg(fr)).category_mask.numpy_view()); H, W = m.shape[:2]
    cx = int(face[:, 0].mean()); band = m[:, max(0, cx - 80):cx + 80]
    pv = m[int(face[:, 1].mean()), int(face[:, 0].mean())]; person = band == pv      # the value under the face centre is the person
    rows = np.flatnonzero(person.any(1)); return int(rows[0]) if len(rows) else None
def lastruns(x, t0, t1):
    return x
res = {}
for n, pre in PRE.items():
    f = next(CL.glob(pre + "*.mp4")); fr, fps = frames(f); N = len(fr); H, W = fr[0].shape[:2]
    P = []; bad = 0; multi = 0
    for k in range(N):
        fs = lm(fr[k])
        if len(fs) != 1: multi += (len(fs) > 1); bad += (len(fs) == 0)
        if not fs: P.append(None); continue
        P.append(max(fs, key=lambda a: np.ptp(a[:, 0]) * np.ptp(a[:, 1])))
    ok = [k for k in range(N) if P[k] is not None]
    def at(k):
        p = P[k]; eye = (p[[33, 133, 159, 145]].mean(0) + p[[263, 362, 386, 374]].mean(0)) / 2; return eye, p[152], p[10]
    mid = N // 2; ks = [0, mid, N - 1]; fr3 = {}
    for k in ks:
        if P[k] is None: continue
        eye, chin, top = at(k); ht = head_top(fr[k], P[k])
        fr3[k] = dict(head_top_pct=round(100 * ht / H, 1) if ht is not None else None, eyes_pct=round(100 * eye[1] / H, 1), chin_pct=round(100 * chin[1] / H, 1), head_centre_x_px=round(float(P[k][:, 0].mean()), 1), head_centre_x_pct=round(100 * float(P[k][:, 0].mean()) / W, 1))
    # movement
    C = np.array([P[k][:, :].mean(0) for k in ok]); roll = np.array([np.median([np.degrees(np.arctan2(*(P[k][b] - P[k][a])[::-1])) for a, b in ((33, 263), (133, 362), (234, 454))]) for k in ok])
    scale = np.array([np.linalg.norm(P[k][152] - P[k][10]) for k in ok])
    drift = np.hypot(C[:, 0] - C[0, 0], C[:, 1] - C[0, 1]); vy = C[:, 1]
    w = int(fps * 0.6); ma = np.convolve(vy, np.ones(w) / w, "same"); ex = vy - ma
    nods = 0; i = 0
    while i < len(ex):  # a nod = a dip of at least 6 px below the 0.6 s average that returns, with a peak-to-trough of at least 10 px
        if ex[i] > 6: j = i
        else: i += 1; continue
        seg = []; 
        while j < len(ex) and ex[j] > 2: seg.append(ex[j]); j += 1
        k0 = max(0, i - int(fps * 0.4)); k1 = min(len(ex), j + int(fps * 0.4))
        if max(seg) - ex[k0:k1].min() >= 10: nods += 1
        i = j + 1
    gap = lambda k: abs(P[k][14, 1] - P[k][13, 1]) / np.linalg.norm(P[k][152] - P[k][10])
    # camera: background regions against first frame
    g = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY).astype(np.float32) for x in fr]
    regs = {"wall": (200, 0, 500, 270), "shelf_and_plant": (0, 100, 140, 800), "lamp": (530, 300, 715, 640), "laptop": (150, 1200, 560, 1280)}
    cam = {}
    for rn, (x0, y0, x1, y1) in regs.items():
        base = g[0][y0:y1, x0:x1]; d = [float(np.abs(g[k][y0:y1, x0:x1] - base).mean()) for k in range(N)]
        sh = []
        if rn == "laptop": cam[rn] = dict(mean_abs_diff_max=round(max(d), 2), mean_abs_diff_last=round(d[-1], 2), shift_px_max=None); continue
        win = cv2.createHanningWindow((x1 - x0, y1 - y0), cv2.CV_32F)
        for k in range(1, N, 3):
            (dx, dy), _ = cv2.phaseCorrelate(base, g[k][y0:y1, x0:x1], win); sh.append(float(np.hypot(dx, dy)))
        cam[rn] = dict(mean_abs_diff_max=round(max(d), 2), mean_abs_diff_last=round(d[-1], 2), shift_px_max=round(max(sh), 2))
    # stills
    sp = AU[str(n)]; tmid = (sp["first_word_start_s"] + sp["last_word_end_s"]) / 2
    still_k = {"first": 0, "middle": mid, "mid_speech": min(N - 1, int(tmid * fps)), "last": N - 1}
    for nm, k in still_k.items(): cv2.imwrite(str(ST / f"clip{n}-{nm}.jpg"), cv2.resize(fr[k], (180, 320)))
    r = dict(file=f.name, width=W, height=H, fps=fps, frames=N, frames_without_face=bad, frames_with_more_than_one_face=multi, framing={"first": fr3.get(0), "middle": fr3.get(mid), "last": fr3.get(N - 1)},
             mouth_opening_first=round(float(gap(0)), 4), mouth_opening_last=round(float(gap(N - 1)), 4), mouth_opening_max=round(float(max(gap(k) for k in ok)), 4),
             head_first_to_last_px=round(float(np.hypot(*(P[N - 1].mean(0) - P[0].mean(0)))), 1), max_roll_deg=round(float(np.abs(roll - roll[0]).max()), 2), max_roll_abs_deg=round(float(np.abs(roll).max()), 2),
             max_head_drift_px=round(float(drift.max()), 1), vertical_range_px=round(float(np.ptp(vy)), 1), head_nods=int(nods), face_scale_change_pct=round(float(100 * (scale.max() - scale.min()) / scale[0]), 1), camera=cam)
    if n == 9:
        L = [(P[k][468, 1] - P[k][159, 1]) / (P[k][145, 1] - P[k][159, 1] + 1e-6) for k in range(N) if P[k] is not None and len(P[k]) > 473]
        R = [(P[k][473, 1] - P[k][386, 1]) / (P[k][374, 1] - P[k][386, 1] + 1e-6) for k in range(N) if P[k] is not None and len(P[k]) > 473]
        gz = (np.array(L) + np.array(R)) / 2; ea = np.array([(P[k][145, 1] - P[k][159, 1] + P[k][374, 1] - P[k][386, 1]) / (2 * np.linalg.norm(P[k][152] - P[k][10])) for k in range(N)])
        nose = np.array([(P[k][1, 1] - at(k)[0][1]) / np.linalg.norm(P[k][152] - P[k][10]) for k in range(N)])
        base = float(np.median(gz[:int(fps * 0.8)])); nb = float(np.median(nose[:int(fps * 0.8)]))
        tt = np.arange(N) / fps
        op = np.array([(P[k][145, 1] - P[k][159, 1] + P[k][374, 1] - P[k][386, 1]) / 2 for k in range(N)]); op0 = float(np.median(op[:int(fps * 0.8)]))
        tt = np.arange(N) / fps; dnraw = (op < 0.72 * op0) | (gz < base - 0.12)
        idx = np.flatnonzero(dnraw); segs = []
        for i in idx:
            if segs and i - segs[-1][1] <= int(fps * 0.3): segs[-1][1] = i
            else: segs.append([i, i])
        blinks = [s_ for s_ in segs if (s_[1] - s_[0] + 1) / fps < 0.25]; segs = [s_ for s_ in segs if (s_[1] - s_[0] + 1) / fps >= 0.25]
        lens_ok = (op > 0.85 * op0) & (np.abs(gz - base) < 0.08)
        back = None
        if segs:
            for i in range(segs[-1][1] + 1, N - 2):
                if lens_ok[i:i + 3].all(): back = round(float(tt[i]), 2); break
        r["glance"] = dict(method="eyes counted as down when the eyelid opening is under 72% of its start value or the iris sits 0.12 below its start position; runs shorter than 0.25 s are blinks",
                           gaze_ratio_baseline=round(base, 3), eyes_down_segments_s=[[round(float(tt[a_]), 2), round(float(tt[b_]), 2)] for a_, b_ in segs], eyes_first_down_s=round(float(tt[segs[0][0]]), 2) if segs else None,
                           eyes_back_on_lens_s=back, blink_times_s=[round(float(tt[a_]), 2) for a_, b_ in blinks], eyelid_opening_ratio_every_0_25s={f"{t:.2f}": round(float(op[int(t * fps)] / op0), 2) for t in np.arange(0, tt[-1], 0.25)},
                           last_frame_gaze_ratio=round(float(gz[-1]), 3), last_frame_eyelid_opening_ratio=round(float(op[-1] / op0), 2), last_frame_on_lens=bool(lens_ok[-1]),
                           last_vs_first_head_px=round(float(np.hypot(*(P[N - 1].mean(0) - P[0].mean(0)))), 1))
        for t in (2.8, 3.4, 4.0, 4.6): cv2.imwrite(str(ST / f"clip9-glance-{t}.jpg"), cv2.resize(fr[min(N - 1, int(t * fps))], (180, 320)))
    res[n] = r; print("clip", n, "done", file=sys.stderr)
print(json.dumps(res, indent=1, default=float))
