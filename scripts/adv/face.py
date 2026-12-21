"""Face zone over time, in 1080x1920 output px, from the layout numbers in project.json `intro.head` (source px on the 720x1280 clips, x1.5 to output).

head keys used (all in source px): centered_top, centered_chin, centered_face_xc, centered_half_width, low_top, low_chin, low_face_xc, low_half_width.
`face_margin` (project.json, output px, default 0) grows the box on every side. Without the chin / half-width keys there is no face zone (face_available is False).

The zone follows the picture: the centered box before the glide, the box moved and scaled by the glide's own transform (video.ease, scale_end, tx, ty) while it
runs, then the low box. In `split` glides (line 1 keeps playing after the glide) the centered box stays in the glide's end transform until the next line starts.
`write(C)` saves output/<p>/timing/face.json (one box per frame) for safezone.js and report.py.
"""
import json

from .video import ease, load_timing

KEYS = ("centered_top", "centered_chin", "centered_face_xc", "centered_half_width", "low_top", "low_chin", "low_face_xc", "low_half_width")
K = 1080 / 720


def available(C):
    h = (C.get("intro") or {}).get("head") or {}
    return all(k in h for k in KEYS)


def _box(h, which):
    xc, hw = h[f"{which}_face_xc"] * K, h[f"{which}_half_width"] * K
    return [xc - hw, h[f"{which}_top"] * K, xc + hw, h[f"{which}_chin"] * K]


def _tf(b, S, TX, TY, e):
    s = 1 + (S - 1) * e
    return [b[0] * s + TX * e, b[1] * s + TY * e, b[2] * s + TX * e, b[3] * s + TY * e]


def _union(a, b):
    return [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]


def box_at(C, tm, t):
    """Face box [x0, y0, x1, y1] at output time t, or None when the project has no face zone."""
    if not available(C):
        return None
    h = C["intro"]["head"]; g = tm.get("glide"); fps = C["video"]["fps"]; m = C.get("face_margin", 0)
    cen, low = _box(h, "centered"), _box(h, "low")
    it = C["intro"]
    if not g and it.get("glide") is False:
        # no glide: the line `intro.line` keeps the centered framing; after the first pause cut it is punched in around intro.punch_in.anchor
        l1 = next(x for x in tm["lines"] if x["line"] == it["line"]); nxt = [x for x in tm["lines"] if x["line"] > l1["line"]]
        nxt_off = nxt[0]["offset"] if nxt else tm["total"]
        pi = it.get("punch_in"); cut_t = l1["offset"] + (sum(y - x for x, y in l1["groups"][0][:1]) / fps if l1.get("groups") else l1["length"])
        if t >= nxt_off - 1e-9:
            b = low
        elif pi and t >= cut_t - 1e-9:
            z = 1 + pi["percent"] / 100.0; ax, ay = pi["anchor"]
            b = [ax + (cen[0] - ax) * z, ay + (cen[1] - ay) * z, ax + (cen[2] - ax) * z, ay + (cen[3] - ay) * z]
        else:
            b = cen
    elif not g:
        b = low
    else:
        gs, ge, N = g["start"], g["end"], g["frames"]
        l1 = next(x for x in tm["lines"] if x["line"] == C["intro"]["line"])
        nxt = [x for x in tm["lines"] if x["line"] > l1["line"]]
        nxt_off = nxt[0]["offset"] if nxt else tm["total"]
        if t < gs - 1e-9:
            b = cen
        elif t < ge - 1e-9:
            e = ease(min(max((t - gs) * fps / N, 0), 1))
            b = _tf(cen, g["scale_end"], g["tx"], g["ty"], e)
            if not g.get("split"):
                b = _union(b, low)          # crossfade into the next clip: both framings are on screen
        else:
            b = _tf(cen, g["scale_end"], g["tx"], g["ty"], 1) if (g.get("split") and t < nxt_off - 1e-9) else low
    return [b[0] - m, b[1] - m, b[2] + m, b[3] + m]


def write(C):
    tm = load_timing(C); fps = C["video"]["fps"]; total = tm["total"]
    frames = []
    for k in range(int(round(total * fps)) + 1):
        t = k / fps
        b = box_at(C, tm, t)
        frames.append([round(t, 4)] + ([round(v, 1) for v in b] if b else [None] * 4))
    out = dict(available=available(C), fps=fps, margin=C.get("face_margin", 0), head=(C.get("intro") or {}).get("head"), frames=frames)
    p = C["paths"]["timing"] / "face.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out) + "\n")
    return p
