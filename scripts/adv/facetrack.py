"""Measured face position in every clip (`build.py <project> check-clips`, studio manifest `project.face_track`).

Detector: OpenCV's bundled Haar cascades (opencv-python-headless, pinned in requirements.txt). Nothing is downloaded at run time. The cascades are tried in order
(frontalface_default, alt2, alt); the first that finds a face wins, the largest face is taken. If a sample finds no face it is null: never guessed.
YuNet (cv2.FaceDetectorYN) is used only when a committed model file exists at style/models/face_detection_yunet_2023mar.onnx and the Haar cascades missed; it is not needed
for the current clips (no misses), so no model file is in the repo.

Samples: every SAMPLE_STEP seconds from t = 0, plus the last frame. Numbers are in 1080x1920 px (the clip's pixels x 1080 / clip width), as the video is placed.
A sample is {t, xc, half_w, top, chin}: face-box centre x, half of its width, top y, chin (bottom) y. The Haar box runs from the brow to the chin: its top is below the
skull top, so `top` here is lower than the hand-measured head top in `intro.head`; the chin lines up with it.
"""
import json
import os
from pathlib import Path

import cv2

from . import cfgmod

SAMPLE_STEP = 0.25
CASCADES = ("haarcascade_frontalface_default.xml", "haarcascade_frontalface_alt2.xml", "haarcascade_frontalface_alt.xml")
YUNET = cfgmod.ROOT / "style" / "models" / "face_detection_yunet_2023mar.onnx"
_C = {}


def _cascade(name):
    if name not in _C:
        c = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, name))
        if c.empty():
            raise SystemExit(f"face track: bundled cascade {name} did not load (opencv-python-headless installed?)")
        _C[name] = c
    return _C[name]


def detect(frame):
    """Largest face as (x, y, w, h) in frame pixels, or None."""
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    m = max(48, frame.shape[1] // 9)
    for n in CASCADES:
        r = _cascade(n).detectMultiScale(g, 1.1, 5, minSize=(m, m))
        if len(r):
            return tuple(int(v) for v in max(r, key=lambda b: b[2] * b[3]))
    if YUNET.exists():
        d = cv2.FaceDetectorYN.create(str(YUNET), "", (frame.shape[1], frame.shape[0]), 0.6)
        _, r = d.detect(frame)
        if r is not None and len(r):
            b = max(r, key=lambda b: b[2] * b[3])
            return tuple(int(v) for v in b[:4])
    return None


def sample_times(dur, fps, n):
    last = (n - 1) / fps
    ts = [round(k * SAMPLE_STEP, 3) for k in range(int(last / SAMPLE_STEP + 1e-9) + 1)]
    if abs(ts[-1] - last) > 1e-3:
        ts.append(round(last, 3))
    return ts


def measure_clip(path, stills=None, tag=""):
    """-> dict(file, duration, samples=[{t,xc,half_w,top,chin}|null...], missed=[t...], width, height). `stills`: folder for first / middle / last stills with the box drawn."""
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    k = 1080 / w
    want = {int(round(t * fps)): t for t in sample_times(n / fps, fps, n)}
    out, missed, frames, i = [], [], {}, 0
    while i <= max(want):
        ok, f = cap.read()
        if not ok:
            break
        if i in want:
            b = detect(f); t = want[i]
            if b is None:
                out.append(dict(t=t)); missed.append(t); frames[t] = (f, None)
            else:
                x, y, bw, bh = b
                out.append(dict(t=t, xc=round((x + bw / 2) * k, 1), half_w=round(bw / 2 * k, 1), top=round(y * k, 1), chin=round((y + bh) * k, 1)))
                frames[t] = (f, out[-1])
        i += 1
    cap.release()
    samples = [o if "xc" in o else None for o in out]
    for o, s in zip(out, samples):
        if s is None:
            o.clear()
    ts = [t for t in (sorted(frames))]
    if stills and ts:
        Path(stills).mkdir(parents=True, exist_ok=True)
        for name, t in (("first", ts[0]), ("middle", ts[len(ts) // 2]), ("last", ts[-1])):
            f, s = frames[t]
            im = cv2.resize(f, (1080, int(round(h * k))))
            if s:
                x0, x1 = int(s["xc"] - s["half_w"]), int(s["xc"] + s["half_w"])
                cv2.rectangle(im, (x0, int(s["top"])), (x1, int(s["chin"])), (60, 220, 80), 3)
                cv2.line(im, (0, int(s["top"])), (1080, int(s["top"])), (60, 60, 255), 2)
                cv2.line(im, (0, int(s["chin"])), (1080, int(s["chin"])), (255, 120, 40), 2)
                cv2.putText(im, f"{tag} {name} t={t}s  top {s['top']}  chin {s['chin']}  xc {s['xc']}", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 3)
            else:
                cv2.putText(im, f"{tag} {name} t={t}s  NO FACE FOUND", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (60, 60, 255), 3)
            cv2.imwrite(str(Path(stills) / f"{tag}-{name}.png"), im)
    return dict(file=Path(path).name, duration=round(n / fps, 3), samples=samples, missed=missed, width=w, height=h)


def track(C, stills=None):
    """One entry per script line: {line, file, duration, samples, missed}. Lines whose clip is missing are skipped."""
    res = []
    for L in C["lines"]:
        p = C["paths"]["clips"] / L["clip"]
        if not p.exists():
            continue
        r = measure_clip(p, stills, f"line-{L['id']}")
        res.append(dict(line=L["id"], file=r["file"], duration=r["duration"], samples=r["samples"], missed=r["missed"]))
    return res


def framing(C, tr):
    """Framing check on the measured numbers: median face of each clip against the project's intro.head (line of the glide: centred numbers, other lines: low numbers).
    Informational: the Haar box starts at the brow, so only the chin and the centre are compared strictly (40 px), the width within 25 %."""
    h = (C.get("intro") or {}).get("head") or {}
    rows = []
    for e in tr:
        ss = [s for s in e["samples"] if s]
        if not ss or "low_chin" not in h:
            rows.append(dict(line=e["line"], status="no measurement" if not ss else "no intro.head numbers")); continue
        med = lambda k: sorted(s[k] for s in ss)[len(ss) // 2]
        which = "centered" if e["line"] == (C.get("intro") or {}).get("line") else "low"
        want = dict(xc=h[f"{which}_face_xc"] * 1.5, half_w=h[f"{which}_half_width"] * 1.5, chin=h[f"{which}_chin"] * 1.5)
        got = dict(xc=med("xc"), half_w=med("half_w"), chin=med("chin"))
        ok = abs(got["xc"] - want["xc"]) <= 40 and abs(got["chin"] - want["chin"]) <= 40 and abs(got["half_w"] / want["half_w"] - 1) <= 0.25
        rows.append(dict(line=e["line"], against=which, measured={k: round(v, 1) for k, v in got.items()}, config={k: round(v, 1) for k, v in want.items()}, status="ok" if ok else "differs"))
    return rows
