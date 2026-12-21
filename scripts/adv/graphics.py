#!/usr/bin/env python3
"""Config-driven HyperFrames project builder (looks A, B, C, D; D = Dynamic Island capsules, scripts/adv/looks.py). Run by `scripts/build.py <project> graphics`.

    python3 scripts/adv/graphics.py <project>

Reads projects/<project>/project.json and the timing JSON (timing_lock if set, else output/<project>/timing/timing.json).
Writes .build/<project>/graphics/{index.html,compositions/*,assets/*} and output/<project>/timing/sfx.json (sound-effect events).
Scene types: drag-drop-file (single_file option), command-stats, toggles, command-timeline, toolkit (together option), idle-brief, brief-to-ad-reveal, handoff-wait, brief-written, straight-through, send-any, end-card (see docs/ad-video-system.md).
Inserts (optional `inserts` in project.json): kinetic-text, iso-explainer, data-story, photo-promo, walkthrough, ai-glow, minimal-scene (scripts/adv/inserts.py).
"""
import json
import math
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from adv import cfgmod, inserts as INS, looks  # noqa: E402

C = cfgmod.load(sys.argv[1])
V3 = C["paths"]["graphics"]
TM = json.loads(C["paths"]["timing_file"].read_text())
W, H = C["video"]["width"], C["video"]["height"]
TOTAL = round(TM["total"], 3)
LINES = {it["line"]: it for it in TM["lines"]}
BOX = dict(x0=C["safe_zone"]["x0"], x1=C["safe_zone"]["x1"], y0=C["safe_zone"]["y0"], y1=C["safe_zone"]["y1"])
CAP_TOP, CAP_H = C["caption"]["y"], C["caption"]["height"]
CAP_SIZE, CAP_MAXW = C["caption"]["size"], C["caption"]["max_words"]
LOOK = (os.environ.get("ADV_LOOK") if os.environ.get("ADV_PACK") else None) or C["look"]   # ADV_LOOK: only for the preview pack run (scripts/adv/preview.py)
assert LOOK in looks.LOOKS, f"look must be one of {looks.LOOKS}, got {LOOK!r}"
AMBER = looks.accent(C, LOOK)

(V3 / "compositions").mkdir(parents=True, exist_ok=True)
(V3 / "assets" / "logos").mkdir(parents=True, exist_ok=True)
def logo_file(n):
    """A logo name may carry its own extension ("hyperframes.jpeg"); a bare name means a PNG ("claude" -> claude.png)."""
    return n if Path(n).suffix else f"{n}.png"


for n in C["logos"]["names"]:  # supplied files, byte-for-byte
    shutil.copyfile(C["paths"]["logos"] / logo_file(n), V3 / "assets" / "logos" / logo_file(n))
FONT = C.get("font")   # {"family": "Fredoka", "faces": [{"file": "Fredoka-Bold.ttf", "weight": "700 900"}, ...]} (or one "file"): font files from assets/<project>/brand/, used for every on-screen text
FONT_CSS = ""
if FONT:
    (V3 / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    for _fc in (FONT.get("faces") or [dict(file=FONT["file"], weight="100 900")]):
        _ff = C["paths"]["assets"] / "brand" / _fc["file"]
        if not _ff.exists():
            raise SystemExit(f"font file missing: {_ff.relative_to(ROOT)} (config font). Upload it, or remove the `font` key to use Inter.")
        shutil.copyfile(_ff, V3 / "assets" / "fonts" / _fc["file"])
        FONT_CSS += f"@font-face {{ font-family: '{FONT['family']}'; src: url('assets/fonts/{_fc['file']}'); font-weight: {_fc['weight']}; font-style: normal; }}\n"
shutil.copyfile(ROOT / "scripts" / "adv" / "hyperframes.json", V3 / "hyperframes.json")
_base_src = C["paths"]["build"] / "base.mp4"
if _base_src.exists():
    shutil.copyfile(_base_src, V3 / "assets" / "base.mp4")


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def wt(ln, key, nth=0):
    """Start time of the nth approved word of line `ln` containing `key` (None = the first word)."""
    if key is None:
        return LINES[ln]["words"][0]["t"]
    return [w for w in LINES[ln]["words"] if key.lower() in norm(w["w"])][nth]["t"]


def trig(spec):
    if spec.get("at") == "end_hold":   # the start of the end hold (the last frame of the last clip held at the end)
        return TOTAL - TM["end_hold"] + spec.get("offset", 0.0)
    return wt(spec["line"], spec.get("word"), spec.get("nth", 0)) + spec.get("offset", 0.0)


# ------------------------------------------------------------------ scene windows (absolute seconds)
SC = [_s for _s in C["scenes"] if not _s.get("off")]   # "off": true keeps a scene in the config but leaves it out of the build
S = {}
for k, sc in enumerate(SC):
    st = round(trig(sc["start"]), 3) if sc["start"].get("offset") else trig(sc["start"])
    en = None
    if sc.get("until_end"):  # optional: stay on screen until the end of the video (scenes may overlap)
        en = TOTAL
    elif sc.get("end"):  # optional: end here instead of at the next scene's start (the avatar is shown alone in the gap)
        en = round(trig(sc["end"]), 3) if sc["end"].get("offset") else trig(sc["end"])
    elif k + 1 < len(SC):
        nx = SC[k + 1]["start"]
        en = round(trig(nx), 3) if nx.get("offset") else trig(nx)
    S[sc["id"]] = (st, en if en is not None else TOTAL)
last = SC[-1]["id"]
S[last] = (round(S[last][0], 3), TOTAL)
IN = C.get("inserts") or []
_prev = None
for _x in sorted(IN, key=lambda x: trig(x["start"]) + x["start"].get("offset", 0.0) * 0):
    _st = round(trig(_x["start"]), 3); _en = round(_st + _x["seconds"], 3)
    if _en > TOTAL + 1e-6:
        raise SystemExit(f"insert {_x['id']}: ends at {_en} s, after the video ends ({TOTAL} s)")
    if _prev and _st < _prev[1]:
        raise SystemExit(f"insert {_x['id']} starts at {_st} s, before {_prev[0]} ends ({_prev[1]} s): one cutaway at a time")
    if _st < 3.0:
        print(f"note: insert {_x['id']} starts at {_st} s and hides the avatar inside the 3-second hook window; check that is intended")
    for _sid, (_a, _b) in list(S.items()):
        if _st < _b and _en > _a and not _sid.startswith("i"):
            print(f"note: insert {_x['id']} ({_st}-{_en} s) is drawn over part of scene {_sid}; that scene's graphics are hidden under it")
    S[_x["id"]] = (_st, _en); _prev = (_x["id"], _en)


def rel(sid, t):
    return round(max(0.0, t - S[sid][0]), 2)


def dur_of(sid):
    return round(S[sid][1] - S[sid][0], 3)


B = {}
SFX = []  # (absolute time, kind, note, label)
_NOTES = ["E6", "F#6", "A6", "B6", "C#7"]   # A major pentatonic, all inside 1-4 kHz
_ni = [0]


def sfx(sid, r, kind, label, note=None):
    if note is None:
        note = _NOTES[_ni[0] % len(_NOTES)]
        _ni[0] += 1
    SFX.append((round(S[sid][0] + r, 3), kind, note, f"{sid}:{label}"))


# ------------------------------------------------------------------ capsule helper
CAPS = {}


# Free width and height (scenes[].width / scenes[].height): the scene is laid out again inside the requested rectangle, never stretched.
# LY holds the mapping from the scene's default design rectangle (x0, y0) to the requested top-left (X0, Y0): positions move by kx / ky, capsule sizes grow or
# shrink by kx / ky, text keeps its shape (font sizes only step down, never below FONT_MIN px), circles and icons keep their size.
# At the default rectangle kx = ky = 1 and every helper returns its argument unchanged, so the default render is the same as before.
LY = dict(on=False, x0=0, y0=0, X0=0, Y0=0, kx=1.0, ky=1.0, fs=1.0)
FONT_MIN = 26      # px at 1080 wide (about 9 pt on a 390 pt wide phone): no text is stepped down below this


class E:
    """A symbolic length (unitless px) for the preview pack: the same layout code runs on E values and yields CSS calc() with var(--X) var(--Y) var(--W) var(--H).
    Printing an E gives \x01expr\x02 (pack_css() turns `\x01expr\x02px` into calc((expr)*1px))."""
    def __init__(self, x):
        self.x = x

    @staticmethod
    def c(v):
        if isinstance(v, E):
            return v.x
        v = round(float(v), 4)
        return str(int(v)) if v == int(v) else repr(v)

    def _op(self, o, op, rev=False):
        a, b = (E.c(o), self.x) if rev else (self.x, E.c(o))
        return E(f"({a} {op} {b})")
    __add__ = lambda s, o: s._op(o, "+")
    __radd__ = lambda s, o: s._op(o, "+", True)
    __sub__ = lambda s, o: s._op(o, "-")
    __rsub__ = lambda s, o: s._op(o, "-", True)
    __mul__ = lambda s, o: s._op(o, "*")
    __rmul__ = lambda s, o: s._op(o, "*", True)
    __truediv__ = lambda s, o: s._op(o, "/")
    __rtruediv__ = lambda s, o: s._op(o, "/", True)
    __floordiv__ = __truediv__
    __neg__ = lambda s: E(f"(-{s.x})")
    __round__ = lambda s, n=None: s

    def __lt__(s, o):
        raise TypeError("E cannot be compared: use _min / _max")
    __gt__ = __le__ = __ge__ = __lt__

    def __format__(self, spec):
        return f"\x01{self.x}\x02"
    __str__ = lambda s: s.__format__("")


def _min(*a):
    return E("min(" + ", ".join(E.c(x) for x in a) + ")") if any(isinstance(x, E) for x in a) else min(*a)


def _max(*a):
    return E("max(" + ", ".join(E.c(x) for x in a) + ")") if any(isinstance(x, E) for x in a) else max(*a)


def pack_css(t):
    """\x01expr\x02px -> calc((expr) * 1px)"""
    t = re.sub(r"\x01([^\x02]*)\x02px", lambda m: f"calc(({m.group(1)}) * 1px)", t)
    assert "\x01" not in t, "a symbolic length was used without px"
    return t


def _n(v):
    if isinstance(v, E):
        return v
    v = round(v, 2)
    return int(v) if v == int(v) else v


def mx(v):
    """x position in the scene's design coordinates -> output x."""
    return _n(LY["X0"] + (v - LY["x0"]) * LY["kx"]) if LY["on"] else v


def my(v):
    return _n(LY["Y0"] + (v - LY["y0"]) * LY["ky"]) if LY["on"] else v


def dxs(v):
    """a horizontal length that follows the rectangle (capsule width, travel distance)."""
    return _n(v * LY["kx"]) if LY["on"] else v


def dys(v):
    return _n(v * LY["ky"]) if LY["on"] else v


def fpx(n):
    """font size: unchanged at fs 1; otherwise scaled by fs but never below min(n, FONT_MIN)."""
    if not LY["on"] or (not isinstance(LY["fs"], E) and LY["fs"] >= 1):
        return n
    if isinstance(LY["fs"], E):
        return _max(min(n, FONT_MIN), n * LY["fs"])
    return max(min(n, FONT_MIN), round(n * LY["fs"]))


def fonts(html):
    """step every inline font-size down with the layout (text is never stretched)."""
    if not LY["on"] or (not isinstance(LY["fs"], E) and LY["fs"] >= 1):
        return html
    return re.sub(r"font-size:\s*(\d+(?:\.\d+)?)px", lambda m: f"font-size:{fpx(float(m.group(1)))}px", html)


def capsule(sid, cid, left, top, w, h, inner, r=None, float_=True, style="", raw=False):
    cid = cid.replace("@@", sid)
    inner = inner.replace("@@", sid)
    if LY["on"]:
        if not raw:                      # raw: the caller already computed the output rectangle
            left, top, w, h = mx(left), my(top), dxs(w), dys(h)
        inner, style = fonts(inner), fonts(style)
    r = r if r is not None else _min(h // 2, 84)
    if LOOK in looks.RADIUS:
        r = _min(r, looks.RADIUS[LOOK], h // 2)
    CAPS.setdefault(sid, []).append(dict(id=cid, left=left, top=top, w=w, h=h, float=float_))
    return (f'    <div class="fl" id="{cid}-fl" style="left:{left}px;top:{top}px;width:{w}px;height:{h}px">'
            f'<div class="cap" id="{cid}" style="border-radius:{_n(r)}px;{style}"><div class="ct" id="{cid}-ct">{inner}</div></div></div>')


def geom_json(sid):
    g = {}
    if LY.get("sym"):
        return "{}"
    for c in CAPS[sid]:
        head = min(c["top"] - BOX["y0"], BOX["y1"] - (c["top"] + c["h"]))
        f = min(0.06, 2 * head / c["h"]) if head > 0 else 0
        s = round(f * 17, 2)
        g[c["id"]] = dict(cx=c["left"] + c["w"] / 2, cy=c["top"] + c["h"] / 2, w=c["w"], h=c["h"], s=s if s >= 0.35 else 0,
                          fy0=-3 if c["top"] - 3 >= BOX["y0"] else 0, fy1=3 if c["top"] + c["h"] + 3 <= BOX["y1"] else 0,
                          fl=c["float"])
    return json.dumps(g)


# ------------------------------------------------------------------ shared CSS / JS
COMMON_CSS = """
#root { position: absolute; inset: 0; font-family: 'Inter', sans-serif; color: #FFFFFF; }
#root * { box-sizing: border-box; margin: 0; padding: 0; }
.fl { position: absolute; }
.cap { position: relative; width: 100%; height: 100%; background: #05060A; border: 1px solid rgba(255,255,255,0.09);
  box-shadow: 0 28px 80px rgba(0,0,0,0.55); }
.ct { position: absolute; inset: 0; display: flex; align-items: center; }
.sp { display: inline-block; background: #FFB84D; color: #05060A; font-weight: 700; font-size: 28px; line-height: 1; padding: 7px 20px 8px; border-radius: 999px; }
.ico { position: relative; width: 104px; height: 104px; border-radius: 50%; background: #11131A; display: flex; align-items: center; justify-content: center; flex: none;
  border: 1px solid rgba(255,255,255,0.09); }
.glow { position: absolute; inset: -2px; border-radius: 50%; box-shadow: 0 0 0 3px rgba(255,184,77,0.6), 0 0 28px rgba(255,184,77,0.55); }
.lg { position: relative; width: 104px; height: 104px; border-radius: 50%; background: #FFFFFF; display: flex; align-items: center; justify-content: center; flex: none; }
.lg img { width: 72px; height: 72px; object-fit: contain; display: block; }
.dot { width: 56px; height: 56px; flex: none; border-radius: 50%; border: 3px solid rgba(255,255,255,0.38); display: flex; align-items: center; justify-content: center; }
.dot svg { opacity: 0; }
.lbl { font-weight: 600; letter-spacing: -0.01em; }
.caret { display: inline-block; width: 4px; height: 1em; background: #FFB84D; vertical-align: -0.12em; margin-left: 3px; }
.send { width: 56px; height: 56px; flex: none; border-radius: 50%; background: #FFB84D; display: flex; align-items: center; justify-content: center; }
"""
COMMON_JS = """
const SEL = (s) => document.querySelector(s);
const PX = 476, PY = 330, PW = 132, PH = 46;       // the island pill: capsules grow out of it and shrink back into it
const NF = (n, per) => Math.ceil(D / per) + 1;
function hide(id) {
  const g = G[id];
  gsap.set("#" + id, { x: PX - g.cx, y: PY - g.cy, scaleX: PW / g.w, scaleY: PH / g.h, opacity: 0 });
  gsap.set("#" + id + "-ct", { opacity: 0, scale: 0.96 });
}
function grow(tl, id, t) {
  const g = G[id];
  tl.to("#" + id, { opacity: 1, duration: 0.04 }, t);
  tl.to("#" + id, { x: 0, duration: 0.34, ease: "expo.out" }, t);
  tl.to("#" + id, { y: 0, duration: 0.38, ease: "power3.out" }, t);
  tl.to("#" + id, { scaleX: 1, duration: 0.36, ease: "expo.out" }, t + 0.03);
  tl.to("#" + id, { scaleY: 1, duration: 0.44, ease: g.s > 0 ? "back.out(" + g.s + ")" : "expo.out" }, t + 0.02);
  tl.to("#" + id + "-ct", { opacity: 1, duration: 0.18, ease: "power2.out" }, t + 0.16);
  tl.to("#" + id + "-ct", { scale: 1, duration: 0.34, ease: "back.out(1.6)" }, t + 0.16);
}
function rise(tl, id, t) {                       // gentle float-in for list rows (end card)
  gsap.set("#" + id, { y: 34, opacity: 0, scale: 0.94 });
  tl.to("#" + id, { y: 0, opacity: 1, scale: 1, duration: 0.7, ease: "expo.out" }, t);
}
function shrink(tl, id, t, d) {
  const g = G[id];
  tl.to("#" + id + "-ct", { opacity: 0, duration: 0.14, ease: "power2.in" }, t);
  tl.to("#" + id, { x: PX - g.cx, y: PY - g.cy, scaleX: PW / g.w, scaleY: PH / g.h, duration: d, ease: "power3.inOut" }, t + 0.02);
  tl.to("#" + id, { opacity: 0, duration: 0.05 }, t + d - 0.01);
}
function exitAll(tl, ids, lead, d) { lead = lead || 0.42; d = d || 0.36; ids.forEach((id) => shrink(tl, id, D - lead, d)); }
function drift(tl, ids) {                          // every capsule floats +-3 px (clamped at the safe-box edges)
  ids.forEach((id, i) => {
    const g = G[id]; if (!g.fl || (g.fy0 === 0 && g.fy1 === 0)) return;
    const per = 2.2 + (i % 4) * 0.35;
    gsap.set("#" + id + "-fl", { y: g.fy0 + (g.fy1 - g.fy0) * ((i * 0.37) % 1) });
    tl.to("#" + id + "-fl", { y: g.fy1, duration: per, ease: "sine.inOut", repeat: NF(0, per), yoyo: true }, 0);
  });
}
function pulse(tl, sel, base, amp, per) {         // soft glow pulse
  gsap.set(sel, { opacity: base });
  tl.to(sel, { opacity: base + amp, duration: per, ease: "sine.inOut", repeat: NF(0, per), yoyo: true }, 0);
}
function tickOn(tl, dot, t) {
  gsap.set(dot + " svg", { opacity: 0, scale: 0.4 });
  tl.to(dot, { backgroundColor: "#FFB84D", borderColor: "#FFB84D", duration: 0.15 }, t);
  tl.to(dot + " svg", { opacity: 1, scale: 1, duration: 0.25, ease: "back.out(2)" }, t);
}
function typeText(tl, el, text, t0, t1) {
  const o = { n: 0 };
  tl.fromTo(o, { n: 0 }, { n: text.length, duration: Math.max(0.1, t1 - t0), ease: "none",
    onUpdate() { el.textContent = text.slice(0, Math.round(o.n)); } }, t0);
}
function blink(tl, sel, t0, t1) {
  gsap.set(sel, { opacity: 0 });
  tl.to(sel, { opacity: 1, duration: 0.02 }, t0);
  tl.fromTo(sel, { opacity: 1 }, { opacity: 0.05, duration: 0.5, ease: "steps(1)", repeat: Math.max(1, Math.round((t1 - t0) / 0.5)), yoyo: true }, t0 + 0.02);
  tl.to(sel, { opacity: 0, duration: 0.02 }, t1);
}
function sendTap(tl, sel, t) {
  tl.to(sel, { scale: 0.82, duration: 0.1, ease: "power2.in" }, t);
  tl.to(sel, { scale: 1, duration: 0.28, ease: "back.out(2.4)" }, t + 0.1);
}
function bounce(tl, sel, t) {
  tl.to(sel, { scale: 1.14, duration: 0.07, ease: "power2.out" }, t);
  tl.to(sel, { scale: 1, duration: 0.14, ease: "power2.inOut" }, t + 0.07);
}
"""
CHECK = '<svg width="28" height="28" viewBox="0 0 26 26" fill="none"><path d="M5 14l5 5 11-12" stroke="#05060A" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
CURSOR = ('<svg width="46" height="52" viewBox="0 0 46 52"><path d="M6 4l32 22-14 3 8 17-7 3-8-17-11 10z" fill="#FFFFFF" stroke="#05060A" stroke-width="3" stroke-linejoin="round"/></svg>')
SEND = '<svg width="28" height="28" viewBox="0 0 30 30" fill="none"><path d="M15 24V7M7 14l8-8 8 8" stroke="#05060A" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
FILE = '<svg width="30" height="36" viewBox="0 0 30 36" fill="none"><path d="M4 2h14l8 8v24H4z" fill="#FFFFFF"/><path d="M18 2v8h8" stroke="#05060A" stroke-width="2.5"/></svg>'
PHOTO = ('<svg width="84" height="84" viewBox="0 0 84 84"><defs><linearGradient id="pg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFB84D"/>'
         '<stop offset="1" stop-color="#E8643A"/></linearGradient></defs><rect width="84" height="84" rx="20" fill="url(#pg)"/>'
         '<circle cx="58" cy="26" r="9" fill="#FFFFFF" opacity=".92"/><path d="M0 84V60l22-22 20 20 14-12 28 24v14z" fill="#05060A" opacity=".55"/></svg>')
IC = lambda inner: f'<svg width="52" height="52" viewBox="0 0 52 52" fill="none" stroke="{AMBER}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round">{inner}</svg>'
ICON_UPLOAD = IC('<path d="M26 34V12M16 21l10-10 10 10M10 40h32"/>')
ICON_SLIDERS = IC('<path d="M8 14h36M8 26h36M8 38h36"/><circle cx="18" cy="14" r="4.5" fill="#05060A"/><circle cx="34" cy="26" r="4.5" fill="#05060A"/><circle cx="22" cy="38" r="4.5" fill="#05060A"/>')
ICON_TERMINAL = IC('<path d="M10 14l12 12-12 12M26 40h16"/>')
ICON_BOLT = IC('<path d="M29 6L12 29h13l-3 17 18-24H27z"/>')
ICON_PLAY = f'<svg width="30" height="34" viewBox="0 0 22 26"><path d="M3 2l17 11L3 24z" fill="{AMBER}"/></svg>'
ICON_GRID = IC('<rect x="9" y="9" width="14" height="14" rx="3"/><rect x="29" y="9" width="14" height="14" rx="3"/><rect x="9" y="29" width="14" height="14" rx="3"/><rect x="29" y="29" width="14" height="14" rx="3"/>')
ICON_MAIL = IC('<rect x="7" y="12" width="38" height="28" rx="6"/><path d="M9 16l17 13 17-13"/>')
ICON_CHAT = IC('<path d="M10 12h32a4 4 0 014 4v18a4 4 0 01-4 4H24l-10 8v-8h-4a4 4 0 01-4-4V16a4 4 0 014-4z" transform="translate(-2 -3)"/>')


def ico(inner, cid=""):
    return f'<div class="ico"><div class="glow" id="{cid}"></div>{inner}</div>'


XF = {}      # scene id -> (dx, dy, scale) from scenes[].offset / scenes[].scale
RECTS = {}   # scene id -> default and final rectangle (resting capsules), offset, scale, hides_avatar


def _caps_rect(sid):
    cs = CAPS.get(sid) or []
    if not cs:
        return None
    return [min(c["left"] for c in cs), min(c["top"] for c in cs), max(c["left"] + c["w"] for c in cs), max(c["top"] + c["h"] for c in cs)]


def scene(sid, dur, body, js, extra=""):
    if sid in XF:
        dx, dy, sc_ = XF[sid]; r = _caps_rect(sid)
        if r and (dx or dy or sc_ != 1):   # scene_xf: scale about the default rectangle's top-left, then move by the offset
            body = (f'    <div id="{sid}-xf" style="position:absolute;inset:0;transform-origin:{r[0]}px {r[1]}px;transform:translate({dx}px,{dy}px) scale({sc_})">\n'
                    f'{body}\n    </div>')
    body = body.replace("@@", sid)
    js = js.replace("@@", sid)
    css = COMMON_CSS + "\n" + extra
    if FONT:
        css = FONT_CSS + css.replace("'Inter', sans-serif", f"'{FONT['family']}', 'Inter', sans-serif")
    if LOOK != "D" and sid != "cap":
        css = looks.recolor(css, LOOK, AMBER) + "\n" + looks.CSS[LOOK]
        body, js = looks.recolor(body, LOOK, AMBER), looks.recolor(js, LOOK, AMBER)
    if LY["on"] and (isinstance(LY["fs"], E) or LY["fs"] < 1):      # the step badge (.sp) takes its size from CSS, not inline
        css += f"\n.sp:not(.spt) {{ font-size: {fpx(28)}px !important; }}"
    return f"""<template>
  <style>
{css}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}">
{body}
  </div>
  <script>
    (function () {{
      const D = {dur};
      const B = {json.dumps(B.get(sid, {}))};
      const G = {geom_json(sid)};
{COMMON_JS}
      const tl = gsap.timeline({{ paused: true }});
{js}
      window.__timelines["{sid}"] = tl;
    }})();
  </script>
</template>
"""


# ------------------------------------------------------------------ beats (relative to scene start) + sounds, per scene type
def beats_drag_drop_file(sid, sc):
    t = {k: trig(v) for k, v in sc["triggers"].items()}
    if sc.get("single_file"):  # one plain file goes into the drop zone: no rows, no photo
        b = dict(file0=rel(sid, t["file"] - 0.95), file_drop=rel(sid, t["file"] + 0.05))
        b["tick"] = round(b["file_drop"] + 0.2, 2)
        B[sid] = b
        sfx(sid, 0.0, "pop", "header"); sfx(sid, 0.14, "tick", "dropzone")
        sfx(sid, b["file_drop"], "tick", "file drop"); sfx(sid, b["tick"], "ding", "file tick")
        return
    assert len(sc["rows"]) == 4
    b = dict(file0=rel(sid, t["file"] - 0.95), file_drop=rel(sid, t["file"] + 0.05),
             row_product=rel(sid, t["file"] + 0.15), row_website=rel(sid, t["website"]),
             photo0=rel(sid, t["photo_start"] - 0.85), photo_drop=rel(sid, t["photo"] + 0.05),
             row_image=rel(sid, t["photo"] + 0.15), row_audience=rel(sid, t["audience"]))
    B[sid] = b
    sfx(sid, 0.0, "pop", "header"); sfx(sid, 0.14, "tick", "dropzone")
    sfx(sid, b["file_drop"], "tick", "file drop"); sfx(sid, b["row_product"], "pop", f"row {sc['rows'][0]}")
    sfx(sid, b["row_website"], "pop", f"row {sc['rows'][1]}"); sfx(sid, b["photo_drop"], "tick", "photo drop")
    sfx(sid, b["row_image"], "pop", f"row {sc['rows'][2]}"); sfx(sid, b["row_audience"], "ding", f"row {sc['rows'][3]}")


def beats_command_stats(sid, sc):
    st = sc["stats"]
    assert [x["mode"] for x in st] == ["flip-word", "tick", "count"], "command-stats expects stats modes flip-word, tick, count"
    b = dict(slash=round(max(0.8, rel(sid, trig(sc["triggers"]["code"])) - 0.2), 2))
    b["menu"] = round(b["slash"] + 0.12, 2)
    b["pick"] = round(b["menu"] + 0.75, 2)
    b["type0"] = round(b["pick"] + 0.22, 2)
    b["send"] = round(rel(sid, trig(st[0]["trigger"])) - 0.1, 2)
    b["type1"] = round(b["send"] - 0.1, 2)
    b["hooks"] = rel(sid, trig(st[0]["trigger"]))
    b["scripts"] = rel(sid, trig(st[1]["trigger"]))
    b["shots"] = rel(sid, trig(st[2]["trigger"]))
    b["fill_end"] = round(dur_of(sid) - 0.6, 2)
    B[sid] = b
    sfx(sid, 0.0, "pop", "header"); sfx(sid, b["slash"], "tick", "slash typed"); sfx(sid, b["menu"], "pop", "slash menu")
    sfx(sid, b["pick"], "tick", "menu pick"); sfx(sid, b["send"], "click", "send")
    sfx(sid, b["hooks"], "pop", f"{st[0]['final']} {st[0]['label']}")
    for i in (0.12, 0.28, 0.44):
        sfx(sid, b["hooks"] + i, "tick", f"{st[0]['label']} flip")
    sfx(sid, b["hooks"] + 0.72, "ding", f"{st[0]['label']} settle")
    sfx(sid, b["scripts"], "pop", f"{st[1]['final']} {st[1]['label']}")
    for i in range(st[1]["final"]):
        sfx(sid, b["scripts"] + 0.14 + 0.14 * i, "tick", f"{st[1]['label']} tick {i + 1}")
    sfx(sid, b["scripts"] + 0.9, "ding", f"{st[1]['label']} settle")
    sfx(sid, b["shots"], "pop", f"{st[2]['final']} {st[2]['label']}"); sfx(sid, b["shots"] + 0.12, "tick", f"{st[2]['label']} count")
    sfx(sid, b["shots"] + 0.5, "ding", f"{st[2]['label']} settle")


def beats_toggles(sid, sc):
    assert len(sc["toggles"]) == 5
    b = dict(toggles=[rel(sid, trig(x["trigger"])) for x in sc["toggles"]])
    b["rows"] = [round(0.14 + 0.12 * i, 2) for i in range(5)]
    B[sid] = b
    sfx(sid, 0.0, "pop", "header")
    for i, r_ in enumerate(b["rows"]):
        sfx(sid, r_, "tick", f"toggle row {i + 1}")
    for i, t_ in enumerate(b["toggles"][:-1]):
        sfx(sid, t_, "tick", f"toggle {sc['toggles'][i]['label']}")
    sfx(sid, b["toggles"][-1], "ding", f"toggle {sc['toggles'][-1]['label']}")


def beats_command_timeline(sid, sc):
    t = {k: trig(v) for k, v in sc["triggers"].items()}
    assert len(sc["chips"]) == 4
    b = dict(type0=rel(sid, t["type"]))
    b["type1"] = round(b["type0"] + 0.75, 2)
    b["send"] = round(max(b["type1"] + 0.15, rel(sid, t["command"])), 2)
    b["run0"] = round(b["send"] + 0.15, 2)
    b["run1"] = round(b["run0"] + 1.1, 2)
    b["banner"] = round(max(b["run1"] + 0.1, rel(sid, t["claude"])), 2)
    b["chips"] = [round(b["banner"] + 0.35 + 0.2 * i, 2) for i in range(4)]
    B[sid] = b
    sfx(sid, 0.0, "pop", "header"); sfx(sid, 0.12, "pop", "command bar"); sfx(sid, b["type0"], "tick", "typing starts")
    sfx(sid, b["send"], "click", "send"); sfx(sid, b["run0"] - 0.05, "pop", "timeline"); sfx(sid, b["run0"] + 0.1, "pop", "progress")
    sfx(sid, b["run1"], "tick", "100%"); sfx(sid, b["banner"], "chime", sc["finished"])
    for i, ct in enumerate(b["chips"]):
        sfx(sid, ct, "tick", f"chip {i + 1}")


def beats_toolkit(sid, sc):
    assert len(sc["tools"]) == 4
    if sc.get("together"):  # all four logo tiles at once, on one trigger; no MCP pill
        t0 = rel(sid, trig(sc["triggers"]["tiles"]))
        B[sid] = dict(caption=round(max(0.0, t0 - 0.12), 2), tiles=t0)
        sfx(sid, B[sid]["caption"], "pop", "built-with caption"); sfx(sid, t0, "pop", "four logo tiles")
        sfx(sid, t0 + 0.14, "tick", "logos settle")
        return
    tl_ = [rel(sid, trig(x["trigger"])) for x in sc["tools"]]
    b = dict(tools=tl_, mcp=rel(sid, trig(sc["triggers"]["mcp"])))
    B[sid] = b
    n0 = sc["tools"][0]["name"]
    sfx(sid, 0.0, "pop", "header"); sfx(sid, tl_[0], "pop", f"{n0} tile"); sfx(sid, tl_[0] + 0.14, "tick", f"{n0} chip")
    sfx(sid, b["mcp"], "tick", "MCP pulse")
    for t_, x in zip(tl_[1:], sc["tools"][1:]):
        sfx(sid, t_, "pop", f"{x['name']} tile"); sfx(sid, t_ + 0.14, "tick", f"{x['name']} chip")


def beats_idle_brief(sid, sc):
    t = sc["triggers"]
    chips = [rel(sid, trig(t[k])) for k in ("editor", "studio", "shoot")]
    B[sid] = dict(chips=chips, waiting=rel(sid, trig(t["waiting"])))
    if t.get("idle"):                           # optional: the status dot flashes on the spoken word "idle"
        B[sid]["idle"] = rel(sid, trig(t["idle"]))
        sfx(sid, B[sid]["idle"], "tick", "idle flash")
    sfx(sid, 0.0, "pop", "brief capsule")
    for lab, c in zip(("Editor", "Studio", "Shoot"), chips):
        sfx(sid, c, "pop", f"{lab} chip")
    sfx(sid, B[sid]["waiting"], "tick", "waiting capsule")


def beats_handoff_wait(sid, sc):
    t = sc["triggers"]
    chips = [rel(sid, trig(t[k])) for k in ("chip1", "chip2", "chip3")]
    B[sid] = dict(chips=chips, bar=rel(sid, trig(t["bar"])))
    if t.get("push"):                           # optional: the wait gets pushed (bar bounce, "going live" dims), one beat per entry
        B[sid]["push"] = [rel(sid, trig(x)) for x in t["push"]]
        for c in B[sid]["push"]:
            sfx(sid, c, "tick", "wait pushed")
    for lab, c in zip(sc["chips"], chips):
        sfx(sid, c, "pop", f"{lab} chip")
    sfx(sid, B[sid]["bar"], "tick", "waiting bar")


def beats_brief_written(sid, sc):
    t = sc["triggers"]
    B[sid] = dict(tick=rel(sid, trig(t["tick"])), handoffs=rel(sid, trig(t["handoffs"])), strike=rel(sid, trig(t["strike"])), ad=rel(sid, trig(t["ad"])))
    sfx(sid, 0.0, "pop", "brief card"); sfx(sid, B[sid]["tick"], "chime", "brief tick")
    sfx(sid, B[sid]["handoffs"], "pop", "handoffs capsule"); sfx(sid, B[sid]["strike"], "tick", "cross-out"); sfx(sid, B[sid]["ad"], "pop", "ad capsule")


def beats_straight_through(sid, sc):
    t = sc["triggers"]
    B[sid] = dict(chips=[rel(sid, trig(t[k])) for k in ("chip1", "chip2", "chip3")], strike=rel(sid, trig(t["strike"])), main=rel(sid, trig(t["main"])),
                  go=rel(sid, trig(t["go"])), done=rel(sid, trig(t["done"])))
    b = B[sid]
    sfx(sid, b["chips"][0], "pop", "role chips"); sfx(sid, b["strike"], "tick", "chips struck out")
    sfx(sid, b["main"], "pop", "straight line capsule"); sfx(sid, b["go"], "tick", "brief goes in"); sfx(sid, b["done"], "chime", "finished ad")


def beats_send_any(sid, sc):
    t = sc["triggers"]
    B[sid] = dict(rows=[rel(sid, trig(t[k])) for k in ("row1", "row2", "row3")], ticks=[rel(sid, trig(t[k])) for k in ("tick1", "tick2", "tick3")])
    b = B[sid]
    if sc.get("finish"):
        b["fin"] = rel(sid, trig(t["finish"]))
        b["card"] = rel(sid, trig(t["card"])) if "card" in t else round(b["fin"] + 0.3, 2)   # when the card itself grows in
        sfx(sid, b["card"] + 0.04, "pop", "finished-ad card")
    sfx(sid, b["rows"][0], "pop", "format rows")
    for lab, c in zip(sc["rows"], b["ticks"]):
        sfx(sid, c, "tick", f"{lab['label']} tick")


def beats_brief_to_ad_reveal(sid, sc):
    t = sc["triggers"]
    B[sid] = dict(frame=rel(sid, trig(t["frame"])), done=rel(sid, trig(t["done"])))
    sfx(sid, 0.0, "pop", "finished-ad header"); sfx(sid, B[sid]["frame"], "pop", "ad frame")
    sfx(sid, B[sid]["done"], "chime", "finished tick")


def beats_end_card(sid, sc):
    b = dict(sc.get("beats") or {})
    for k, v in (sc.get("triggers") or {}).items():   # word triggers (seconds into the scene) replace the fixed beats
        b[k] = rel(sid, trig(v))
    B[sid] = b
    r = sc["rows"]
    sfx(sid, 0.0, "pop", "header"); sfx(sid, b["row1"], "tick", r[0]["label"])
    sfx(sid, b["row2"], "tick", r[1]["label"]); sfx(sid, b["row3"], "tick", r[2]["label"])
    sfx(sid, b["tap"], "click", "tap"); sfx(sid, b["brief"], "chime", "closing line")


def beats_price_card(sid, sc):
    B[sid] = {k: rel(sid, trig(v)) for k, v in sc["triggers"].items()}


def beats_text_overlay(sid, sc):
    B[sid] = {}


BEATS = {"sparkles": beats_text_overlay, "price-card": beats_price_card, "text-overlay": beats_text_overlay, "drag-drop-file": beats_drag_drop_file, "command-stats": beats_command_stats, "toggles": beats_toggles,
         "command-timeline": beats_command_timeline, "toolkit": beats_toolkit, "end-card": beats_end_card,
         "idle-brief": beats_idle_brief, "brief-to-ad-reveal": beats_brief_to_ad_reveal,
         "handoff-wait": beats_handoff_wait, "brief-written": beats_brief_written,
         "straight-through": beats_straight_through, "send-any": beats_send_any}
for _sc in SC:
    BEATS[_sc["type"]](_sc["id"], _sc)
SFX.sort()


# ------------------------------------------------------------------ scenes
def _only_looks(what, ok):
    """The drag-drop-file single_file and toolkit together / no_pill variants are built for these looks only (A and D share the capsule layouts)."""
    if LOOK not in ok:
        raise SystemExit(f"{what} is built for look {' and '.join(ok)} only (project look is {LOOK!r})")


def scene_drag_drop_file(sid, sc):
    if sc.get("single_file"):
        _only_looks("drag-drop-file single_file", ("A", "D"))
        return scene_drag_drop_single(sid, sc)
    if LOOK == "C":
        return scene_drag_drop_file_c(sid, sc)
    def row(i, label, left, top):
        return capsule(sid, f"@@-r{i}", left, top, 402, 112,
                       f'<div style="display:flex;align-items:center;gap:16px;padding-left:28px"><div class="dot" id="@@-d{i}">{CHECK}</div>'
                       f'<span class="lbl" style="font-size:32px">{label}</span></div>')
    hdr = capsule(sid, "@@-h", 64, 320, 824, 190,
                  f'<div style="display:flex;align-items:center;gap:26px;padding-left:44px">{ico(ICON_UPLOAD, "@@-glow")}'
                  f'<div><span class="sp">Step {sc["step"]}</span><div class="lbl" style="font-size:40px;margin-top:12px;white-space:nowrap">{sc["title"]}</div></div></div>')
    dz = capsule(sid, "@@-dz", 64, 530, 824, 160,
                 f'<div id="@@-ring" style="position:absolute;left:16px;top:16px;right:16px;bottom:16px;border-radius:64px;border:3px dashed rgba(255,184,77,0.55)"></div>'
                 f'<div id="@@-hint" class="lbl" style="position:absolute;left:0;right:0;text-align:center;font-size:34px;opacity:.75">{sc["drop_hint"]}</div>'
                 f'<div id="@@-filedone" style="position:absolute;left:60px;top:{_n((dys(160) - 64) / 2)}px;height:64px;padding:0 24px;border-radius:32px;background:#1A1D26;display:flex;align-items:center;gap:12px;opacity:0">{FILE}<span class="lbl" style="font-size:30px">{sc["file_name"]}</span></div>'
                 f'<div id="@@-photodone" style="position:absolute;left:340px;top:{_n((dys(160) - 84) / 2)}px;width:84px;height:84px;opacity:0">{PHOTO}</div>')
    rows = "".join(row(i + 1, lab, 64 + 422 * (i % 2), 710 + 132 * (i // 2)) for i, lab in enumerate(sc["rows"]))
    # dragged chips start at their design position (mapped) and travel to the drop zone's real position, so the travel follows the layout
    dzr = next(c for c in CAPS[sid] if c["id"].endswith("-dz"))
    f0 = (mx(600), my(800)); p0 = (mx(700), my(840)); c1 = (mx(700), my(830)); c2 = (mx(760), my(880))
    fe = (dzr["left"] + 60, dzr["top"] + (dzr["h"] - 64) / 2); pe = (dzr["left"] + 320, dzr["top"] + (dzr["h"] - 84) / 2)
    TW = dict(file=(_n(fe[0] - f0[0]), _n(fe[1] - f0[1])), cur1=(_n(fe[0] + 124 - c1[0]), _n(fe[1] + 26 - c1[1])),
              photo=(_n(pe[0] - p0[0]), _n(pe[1] - p0[1])), cur2=(_n(pe[0] + 80 - c2[0]), _n(pe[1] + 48 - c2[1])))
    drag = (f'<div id="@@-file" style="position:absolute;left:{f0[0]}px;top:{f0[1]}px;height:64px;padding:0 24px;border-radius:32px;background:#1A1D26;border:1px solid rgba(255,255,255,0.18);'
            f'display:flex;align-items:center;gap:12px;opacity:0">{FILE}<span class="lbl" style="font-size:{fpx(30)}px">{sc["file_name"]}</span></div>'
            f'<div id="@@-photo" style="position:absolute;left:{p0[0]}px;top:{p0[1]}px;width:84px;height:84px;opacity:0">{PHOTO}</div>'
            f'<div id="@@-cur1" style="position:absolute;left:{c1[0]}px;top:{c1[1]}px;opacity:0">{CURSOR}</div>'
            f'<div id="@@-cur2" style="position:absolute;left:{c2[0]}px;top:{c2[1]}px;opacity:0">{CURSOR}</div>')
    body = "\n".join([hdr, dz, rows, drag])
    js = """      const caps = ["@@-h", "@@-dz", "@@-r1", "@@-r2", "@@-r3", "@@-r4"];
      caps.forEach(hide);
      gsap.set(["#@@-file", "#@@-photo", "#@@-cur1", "#@@-cur2"], { x: 0, y: 0 });
      grow(tl, "@@-h", 0); grow(tl, "@@-dz", 0.14);
      pulse(tl, "#@@-glow", 0.55, 0.45, 1.3);
      // file drag: a chip + cursor travel into the drop zone, the zone brightens, the chip lands
      tl.to(["#@@-file", "#@@-cur1"], { opacity: 1, duration: 0.2 }, B.file0);
      tl.to("#@@-file", { x: __FX__, y: __FY__, duration: B.file_drop - B.file0 - 0.25, ease: "power2.inOut" }, B.file0 + 0.2);
      tl.to("#@@-cur1", { x: __C1X__, y: __C1Y__, duration: B.file_drop - B.file0 - 0.25, ease: "power2.inOut" }, B.file0 + 0.2);
      tl.to("#@@-ring", { borderColor: "#FFB84D", duration: 0.2 }, B.file_drop - 0.3);
      tl.to("#@@-file", { opacity: 0, scale: 0.85, duration: 0.14 }, B.file_drop);
      tl.to("#@@-hint", { opacity: 0, duration: 0.1 }, B.file_drop);
      tl.to("#@@-cur1", { opacity: 0, duration: 0.2 }, B.file_drop + 0.1);
      gsap.set("#@@-filedone", { scale: 0.7 });
      tl.to("#@@-filedone", { opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.6)" }, B.file_drop);
      grow(tl, "@@-r1", B.row_product); tickOn(tl, "#@@-d1", B.row_product + 0.2);
      grow(tl, "@@-r2", B.row_website); tickOn(tl, "#@@-d2", B.row_website + 0.2);
      // photo drag
      tl.to(["#@@-photo", "#@@-cur2"], { opacity: 1, duration: 0.2 }, B.photo0);
      tl.to("#@@-photo", { x: __PX__, y: __PY__, duration: B.photo_drop - B.photo0 - 0.25, ease: "power2.inOut" }, B.photo0 + 0.2);
      tl.to("#@@-cur2", { x: __C2X__, y: __C2Y__, duration: B.photo_drop - B.photo0 - 0.25, ease: "power2.inOut" }, B.photo0 + 0.2);
      tl.to("#@@-photo", { opacity: 0, scale: 0.85, duration: 0.14 }, B.photo_drop);
      tl.to("#@@-cur2", { opacity: 0, duration: 0.2 }, B.photo_drop + 0.1);
      gsap.set("#@@-photodone", { scale: 0.7 });
      tl.to("#@@-photodone", { opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.6)" }, B.photo_drop);
      grow(tl, "@@-r3", B.row_image); tickOn(tl, "#@@-d3", B.row_image + 0.2);
      grow(tl, "@@-r4", B.row_audience); tickOn(tl, "#@@-d4", B.row_audience + 0.2);
      drift(tl, caps);
      exitAll(tl, caps);"""
    for k, v in (("__FX__", TW["file"][0]), ("__FY__", TW["file"][1]), ("__C1X__", TW["cur1"][0]), ("__C1Y__", TW["cur1"][1]),
                 ("__PX__", TW["photo"][0]), ("__PY__", TW["photo"][1]), ("__C2X__", TW["cur2"][0]), ("__C2Y__", TW["cur2"][1])):
        js = js.replace(k, str(v))
    return scene(sid, dur_of(sid), body, js)




def scene_command_stats(sid, sc):
    if LOOK == "C":
        return scene_command_stats_c(sid, sc)
    ring = ('<div style="position:relative;width:128px;height:128px;flex:none">'
            '<div id="@@-glow" style="position:absolute;inset:6px;border-radius:50%;box-shadow:0 0 30px 6px rgba(255,184,77,0.55)"></div>'
            '<svg id="@@-ring" width="128" height="128" viewBox="0 0 128 128" style="position:absolute;left:0;top:0">'
            '<circle cx="64" cy="64" r="58" fill="none" stroke="rgba(255,255,255,0.12)" stroke-width="12"/>'
            f'<circle id="@@-arc" cx="64" cy="64" r="58" fill="none" stroke="{AMBER}" stroke-width="12" stroke-linecap="round" stroke-dasharray="364.4" stroke-dashoffset="364.4" transform="rotate(-90 64 64)"/></svg>'
            f'<div style="position:absolute;left:12px;top:12px;width:104px;height:104px;border-radius:50%;background:#11131A;display:flex;align-items:center;justify-content:center">{ICON_TERMINAL}</div></div>')
    hdr = capsule(sid, "@@-h", 64, 400, 824, 278,
                  f'<div style="position:absolute;left:36px;top:24px">{ring}</div>'
                  '<div style="position:absolute;left:188px;top:30px;right:30px">'
                  f'<span class="sp">Step {sc["step"]}</span>'
                  f'<div class="lbl" style="font-size:42px;margin-top:10px;line-height:1.1">{sc["title"]}</div>'
                  '<div style="position:relative;height:38px;margin-top:6px;font-size:30px;color:rgba(255,255,255,0.72)">'
                  f'<span id="@@-st1" style="position:absolute;left:0;top:0;white-space:nowrap;color:{AMBER}">{sc["status"][0]}</span>'
                  f'<span id="@@-st2" style="position:absolute;left:0;top:0;white-space:nowrap;opacity:0">{sc["status"][1]}</span>'
                  f'<span id="@@-st3" style="position:absolute;left:0;top:0;white-space:nowrap;opacity:0">{sc["status"][2]}</span></div></div>'
                  f'<div class="sk1" style="position:absolute;left:28px;top:{_n(dys(278) - 106)}px;width:{dxs(768)}px;height:76px;border-radius:38px;background:#12141C;border:1px solid rgba(255,255,255,0.09);display:flex;align-items:center;padding:0 12px 0 28px">'
                  '<div style="flex:1;font-size:26px;font-weight:500;white-space:nowrap;overflow:hidden"><span id="@@-typed"></span><span class="caret" id="@@-caret"></span></div>'
                  f'<div class="send" id="@@-send" style="width:52px;height:52px">{SEND}</div></div>', r=84)
    menu = capsule(sid, "@@-menu", 64, 704, 380, 240,
                   '<div style="padding-left:34px;width:100%;display:flex;flex-direction:column;gap:6px">'
                   f'<div id="@@-m1" class="lbl" style="font-size:34px;padding:8px 22px;border-radius:30px;width:{dxs(300)}px">{sc["menu"][0]}</div>'
                   f'<div class="lbl" style="font-size:34px;padding:8px 22px;opacity:.6">{sc["menu"][1]}</div>'
                   f'<div class="lbl" style="font-size:34px;padding:8px 22px;opacity:.6">{sc["menu"][2]}</div></div>', r=84)

    def stat(i, left, w, num, label):
        return capsule(sid, f"@@-st{i}c", left, 700, w, 248,
                       f'<div style="width:100%;text-align:center"><div id="@@-n{i}" style="font-size:76px;font-weight:300;line-height:1;letter-spacing:-0.02em">{num}</div>'
                       f'<div style="font-size:28px;font-weight:500;margin-top:14px;color:rgba(255,255,255,0.8)">{label}</div></div>', r=88)
    _st = sc["stats"]
    stats = stat(1, 64, 261, "1", _st[0]["label"]) + stat(2, 345, 262, "1", _st[1]["label"]) + stat(3, 627, 261, "0", _st[2]["label"])
    body = "\n".join([hdr, menu, stats])
    js = """      const caps = ["@@-h", "@@-menu", "@@-st1c", "@@-st2c", "@@-st3c"];
      caps.forEach(hide);
      grow(tl, "@@-h", 0);
      pulse(tl, "#@@-glow", 0.45, 0.55, 0.9);
      // ring: spins the whole time and fills 0 -> 72 %
      tl.to("#@@-ring", { rotation: 1440, duration: D, ease: "none", transformOrigin: "50% 50%" }, 0);
      const pr = { p: 0 };
      tl.to(pr, { p: 0.72, duration: B.fill_end - 0.4, ease: "power1.inOut", onUpdate() { SEL("#@@-arc").style.strokeDashoffset = String(364.4 * (1 - pr.p)); } }, 0.4);
      // status line
      tl.to("#@@-st1", { opacity: 0, y: -10, duration: 0.18 }, B.hooks - 0.05);
      gsap.set(["#@@-st2", "#@@-st3"], { y: 10 });
      tl.to("#@@-st2", { opacity: 1, y: 0, duration: 0.22 }, B.hooks);
      tl.to("#@@-st2", { opacity: 0, y: -10, duration: 0.18 }, B.scripts - 0.05);
      tl.to("#@@-st3", { opacity: 1, y: 0, duration: 0.22 }, B.scripts);
      // slash menu, then the typed command with a blinking cursor
      blink(tl, "#@@-caret", B.slash, B.send + 0.1);
      typeText(tl, SEL("#@@-typed"), "/", B.slash, B.slash + 0.08);
      grow(tl, "@@-menu", B.menu);
      tl.to("#@@-m1", { backgroundColor: "rgba(255,184,77,0.9)", color: "#05060A", duration: 0.15 }, B.pick - 0.2);
      shrink(tl, "@@-menu", B.pick, 0.3);
      typeText(tl, SEL("#@@-typed"), __CMD__, B.type0, B.type1);
      sendTap(tl, "#@@-send", B.send);
      // stat capsules pop on the spoken words
      grow(tl, "@@-st1c", B.hooks);
      const fl = { n: 0 };
      tl.to(fl, { n: 8, duration: 0.64, ease: "none", onUpdate() { const k = Math.floor(fl.n); SEL("#@@-n1").textContent = k >= 7 ? __FLIP__ : String(k + 1); } }, B.hooks + 0.1);
      bounce(tl, "#@@-n1", B.hooks + 0.74);
      grow(tl, "@@-st2c", B.scripts);
      const sc = { n: 0 };
      tl.to(sc, { n: __TICKS__, duration: 0.7, ease: "none", onUpdate() { SEL("#@@-n2").textContent = String(Math.max(1, Math.ceil(sc.n - 0.001))); } }, B.scripts + 0.12);
      for (let i = 0; i < __TICKS__; i++) bounce(tl, "#@@-n2", B.scripts + 0.14 + 0.14 * i);
      grow(tl, "@@-st3c", B.shots);
      const sh = { n: 0 };
      tl.to(sh, { n: __COUNT__, duration: 0.45, ease: "power2.out", onUpdate() { SEL("#@@-n3").textContent = String(Math.round(sh.n)); } }, B.shots + 0.1);
      bounce(tl, "#@@-n3", B.shots + 0.55);
      drift(tl, caps);
      exitAll(tl, ["@@-h", "@@-st1c", "@@-st2c", "@@-st3c"], 0.3, 0.26);"""
    js = (js.replace("__CMD__", json.dumps(sc["command"])).replace("__FLIP__", json.dumps(sc["stats"][0]["final"]))
          .replace("__TICKS__", str(sc["stats"][1]["final"])).replace("__COUNT__", str(sc["stats"][2]["final"])))
    return scene(sid, dur_of(sid), body, js)




def scene_toggles(sid, sc):
    if LOOK == "C":
        return scene_toggles_c(sid, sc)
    labels = [x["label"] for x in sc["toggles"]]
    hdr = capsule(sid, "@@-h", 64, 300, 824, 140,
                  f'<div style="display:flex;align-items:center;gap:26px;padding-left:34px">{ico(ICON_SLIDERS, "@@-glow")}'
                  f'<div><span class="sp">Step {sc["step"]}</span><div class="lbl" style="font-size:40px;margin-top:10px;white-space:nowrap">{sc["title"]}</div></div></div>', r=70)
    rows = ""
    for i, lab in enumerate(labels):
        rows += capsule(sid, f"@@-r{i + 1}", 64, 452 + i * 100, 824, 92,
                        f'<div style="display:flex;align-items:center;justify-content:space-between;width:100%;padding:0 22px 0 40px">'
                        f'<span class="lbl" style="font-size:34px">{lab}</span>'
                        f'<div id="@@-tr{i + 1}" style="width:112px;height:62px;border-radius:31px;background:#2A2D38;position:relative;flex:none">'
                        f'<div id="@@-kn{i + 1}" style="position:absolute;left:4px;top:4px;width:54px;height:54px;border-radius:50%;background:#fff;box-shadow:0 3px 8px rgba(0,0,0,.45)"></div></div></div>')
    body = hdr + "\n" + rows
    js = """      const caps = ["@@-h", "@@-r1", "@@-r2", "@@-r3", "@@-r4", "@@-r5"];
      caps.forEach(hide);
      grow(tl, "@@-h", 0);
      B.rows.forEach((t, i) => grow(tl, "@@-r" + (i + 1), t));
      pulse(tl, "#@@-glow", 0.55, 0.45, 1.3);
      B.toggles.forEach((t, i) => {
        const n = i + 1;
        tl.to("#@@-kn" + n, { x: 50, duration: 0.32, ease: "back.out(1.4)" }, t);
        tl.to("#@@-tr" + n, { backgroundColor: "#34C759", duration: 0.3 }, t);
      });
      drift(tl, caps);
      exitAll(tl, caps);"""
    return scene(sid, dur_of(sid), body, js)




def scene_command_timeline(sid, sc):
    if LOOK == "C":
        return scene_command_timeline_c(sid, sc)
    hdr = capsule(sid, "@@-h", 64, 320, 824, 150,
                  f'<div style="display:flex;align-items:center;gap:26px;padding-left:34px">{ico(ICON_BOLT, "@@-glow")}'
                  f'<div><span class="sp">Step {sc["step"]}</span><div class="lbl" style="font-size:38px;margin-top:10px;white-space:nowrap">{sc["title"]}</div></div></div>', r=75)
    cmd = capsule(sid, "@@-c", 64, 490, 824, 100,
                  '<div style="display:flex;align-items:center;width:100%;padding:0 22px 0 44px">'
                  '<div style="flex:1;font-size:42px;font-weight:600"><span id="@@-typed"></span><span class="caret" id="@@-caret"></span></div>'
                  f'<div class="send" id="@@-send" style="width:64px;height:64px">{SEND}</div></div>')
    # bars: the track area is the capsule minus 54 px each side; bar lengths and x follow its width, bar height and row gap follow the capsule height (never above their default)
    tw, th = dxs(824), dys(190)
    kin = (tw - 108) / 716.0; kb = _min(1.0, th / 190.0)
    bh, gap = 34 * kb, 8 * kb; top0 = (th - (3 * bh + 2 * gap)) / 2

    def bar(i, left, width, bg, extra_style=""):
        row = {1: 0, 2: 0, 3: 1, 4: 2}[i]
        return (f'<div id="@@-b{i}" style="position:absolute;left:{_n(54 + (left - 54) * kin)}px;top:{_n(top0 + row * (bh + gap))}px;height:{_n(bh)}px;'
                f'width:{_n(width * kin)}px;border-radius:{_n(bh / 2)}px;background:{bg};{extra_style}"></div>')
    bars = ('<div style="position:relative;width:100%;height:100%;padding:0 54px">'
            + bar(1, 54, 300, "rgba(255,255,255,.34)") + bar(2, 366, 190, "rgba(255,255,255,.22)") + bar(3, 54, 560, AMBER, "opacity:.8")
            + bar(4, 120, 420, "rgba(255,255,255,.18)")
            + f'<div id="@@-head" data-rest-tx="{_n(640 * kin)}px" style="position:absolute;left:54px;top:{_n(th * 22 / 190)}px;width:5px;height:{_n(th - 2 * th * 22 / 190)}px;border-radius:3px;background:#FFFFFF"></div></div>')
    tlc = capsule(sid, "@@-tl", 64, 610, 824, 190, bars, r=80)
    prog = capsule(sid, "@@-p", 64, 820, 824, 120,
                   '<div style="display:flex;align-items:center;gap:22px;width:100%;padding:0 40px 0 52px">'
                   '<div style="flex:1;height:26px;border-radius:13px;background:rgba(255,255,255,.14);overflow:hidden">'
                   f'<div id="@@-fill" style="width:100%;height:100%;background:{AMBER};border-radius:13px;transform-origin:0 50%"></div></div>'
                   '<div id="@@-pct" style="width:120px;text-align:right;font-weight:600;font-size:44px">0%</div></div>')
    banner = capsule(sid, "@@-bn", 64, 610, 824, 130,
                     f'<div style="display:flex;align-items:center;gap:26px;padding-left:22px"><div style="width:90px;height:90px;border-radius:50%;background:#05060A;display:flex;align-items:center;justify-content:center">{ICON_PLAY}</div>'
                     f'<div style="font-weight:700;font-size:58px;color:#05060A;letter-spacing:-0.02em">{sc["finished"]}</div></div>', style=f"background:{AMBER};border-color:rgba(5,6,10,0.25)")
    chips = ""
    for i, (lab, l, t) in enumerate(zip(sc["chips"], (64, 486, 64, 486), (760, 760, 860, 860))):
        chips += capsule(sid, f"@@-k{i + 1}", l, t, 402, 84, f'<div style="width:100%;text-align:center;font-size:34px;font-weight:600">{lab}</div>')
    body = "\n".join([hdr, cmd, tlc, prog, banner, chips])
    js = """      const caps = ["@@-h", "@@-c", "@@-tl", "@@-p", "@@-bn", "@@-k1", "@@-k2", "@@-k3", "@@-k4"];
      caps.forEach(hide);
      gsap.set("#@@-fill", { scaleX: 0 });
      grow(tl, "@@-h", 0); grow(tl, "@@-c", 0.12);
      pulse(tl, "#@@-glow", 0.55, 0.45, 1.3);
      blink(tl, "#@@-caret", B.type0, B.send + 0.1);
      typeText(tl, SEL("#@@-typed"), __CMD__, B.type0, B.type1);
      sendTap(tl, "#@@-send", B.send);
      // timeline + render bar: the playhead runs, the bar fills to 100 %
      grow(tl, "@@-tl", B.run0 - 0.05); grow(tl, "@@-p", B.run0 + 0.08);
      const run = B.run1 - B.run0;
      tl.fromTo("#@@-head", { x: 0 }, { x: __HEADX__, duration: run, ease: "none" }, B.run0 + 0.2);
      tl.to("#@@-fill", { scaleX: 1, duration: run, ease: "none" }, B.run0 + 0.2);
      const pc = { n: 0 };
      tl.to(pc, { n: 100, duration: run, ease: "none", onUpdate() { SEL("#@@-pct").textContent = Math.round(pc.n) + "%"; } }, B.run0 + 0.2);
      shrink(tl, "@@-tl", B.banner - 0.12, 0.26); shrink(tl, "@@-p", B.banner - 0.12, 0.26);
      grow(tl, "@@-bn", B.banner);
      B.chips.forEach((t, i) => grow(tl, "@@-k" + (i + 1), t));
      drift(tl, caps);
      exitAll(tl, ["@@-h", "@@-c", "@@-bn", "@@-k1", "@@-k2", "@@-k3", "@@-k4"]);"""
    js = js.replace("__CMD__", json.dumps(sc["command"])).replace("__HEADX__", str(_n(640 * kin)))
    return scene(sid, dur_of(sid), body, js)




def scene_toolkit(sid, sc):
    if sc.get("together") or not sc.get("pill"):
        _only_looks("toolkit together / no pill", ("A", "D"))
        return scene_toolkit_together(sid, sc)
    if LOOK == "C":
        return scene_toolkit_c(sid, sc)
    hdr = capsule(sid, "@@-h", 64, 300, 824, 168,
                  '<div style="display:flex;align-items:center;justify-content:space-between;width:100%;padding:0 44px">'
                  f'<div class="lbl" style="font-size:38px;line-height:1.2">{"<br>".join(sc["title"])}</div>'
                  f'<div id="@@-mcp" style="background:{AMBER};color:#05060A;font-weight:700;font-size:34px;line-height:1;padding:12px 30px 14px;border-radius:999px">{sc["pill"]}</div></div>')

    def tool(i, logo, name, job, left, top):
        return capsule(sid, f"@@-t{i}", left, top, 402, 224,
                       f'<div style="display:flex;align-items:center;gap:18px;padding-left:26px;width:100%">'
                       f'<div class="lg" id="@@-lg{i}"><img src="assets/logos/{logo_file(logo)}" alt="{name} logo"/></div>'
                       f'<div style="width:{dxs(232)}px"><div class="lbl" style="font-size:34px;white-space:nowrap">{name}</div>'
                       f'<div style="font-size:26px;line-height:1.2;margin-top:6px;color:rgba(255,255,255,0.78)">{job}</div></div></div>', r=84)
    tools = "".join(tool(i + 1, x["logo"], x["name"], x["job"], 64 + 422 * (i % 2), 492 + 244 * (i // 2)) for i, x in enumerate(sc["tools"]))
    body = hdr + "\n" + tools
    js = """      const caps = ["@@-h", "@@-t1", "@@-t2", "@@-t3", "@@-t4"];
      caps.forEach(hide);
      gsap.set(["#@@-lg1", "#@@-lg2", "#@@-lg3", "#@@-lg4"], { scale: 0 });   // only the chip around each logo moves
      grow(tl, "@@-h", 0);
      B.tools.map((t, i) => ["@@-t" + (i + 1), "#@@-lg" + (i + 1), t]).forEach(([id, lg, t]) => {
        grow(tl, id, t);
        tl.to(lg, { scale: 1, duration: 0.4, ease: "back.out(2.2)" }, t + 0.14);
      });
      // the MCP pill pulses once, on the spoken word
      tl.to("#@@-mcp", { scale: 1.22, duration: 0.16, ease: "power2.out" }, B.mcp);
      tl.to("#@@-mcp", { scale: 1, duration: 0.32, ease: "back.out(2)" }, B.mcp + 0.16);
      drift(tl, caps);
      exitAll(tl, caps);"""
    return scene(sid, dur_of(sid), body, js)




def _hl(sc):
    """the end-card headline with its highlighted word in the accent colour (the preview pack draws this from the texts instead: {{hl}})."""
    if LY.get("sym"):
        return "{{hl}}"
    return sc["headline"].replace(sc["highlight"], '<span style="color:' + AMBER + '">' + sc["highlight"] + "</span>")


def scene_end_card(sid, sc):
    if LOOK == "C":
        return scene_end_card_c(sid, sc)
    hdr = capsule(sid, "@@-h", 64, 310, 824, 130,
                  f'<div class="lbl" style="font-size:58px;width:100%;text-align:center;letter-spacing:-0.02em">{_hl(sc)}</div>')

    def row(i, label, icon, top):
        return capsule(sid, f"@@-r{i}", 64, top, 824, 116,
                       f'<div style="display:flex;align-items:center;gap:26px;width:100%;padding:0 40px 0 6px">{ico(icon)}'
                       f'<span class="lbl" style="font-size:42px;flex:1">{label}</span>'
                       f'<svg width="24" height="38" viewBox="0 0 22 34" fill="none"><path d="M4 4l14 13L4 30" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg></div>')
    _IC = {"grid": ICON_GRID, "mail": ICON_MAIL, "chat": ICON_CHAT}
    rows = "".join(row(i + 1, x["label"], _IC[x["icon"]], 460 + 132 * i) for i, x in enumerate(sc["rows"]))
    nb = capsule(sid, "@@-nb", 64, 856, 824, 104,
                 '<div style="width:100%;padding:0 44px;font-size:30px;font-weight:500;line-height:1.25;text-align:center;text-wrap:balance">'
                 + sc["closing"] + '</div>')
    extra = (f'<div id="@@-flash" style="position:absolute;left:{mx(64)}px;top:{my(460)}px;width:{dxs(824)}px;height:{dys(116)}px;border-radius:{_n(dys(116) / 2)}px;background:{AMBER};opacity:0"></div>'
             f'<div id="@@-cur" style="position:absolute;left:0;top:0;opacity:0">{CURSOR}</div>'
             f'<div id="@@-rip" style="position:absolute;left:{_n(mx(698) - 30)}px;top:{_n(my(518) - 30)}px;width:60px;height:60px;border-radius:50%;border:4px solid {AMBER};opacity:0"></div>')
    body = "\n".join([hdr, rows, nb, extra])
    js = """      const caps = ["@@-h", "@@-r1", "@@-r2", "@@-r3", "@@-nb"];
      hide("@@-h"); hide("@@-nb");
      grow(tl, "@@-h", 0);
      rise(tl, "@@-r1", B.row1); rise(tl, "@@-r2", B.row2); rise(tl, "@@-r3", B.row3);
      grow(tl, "@@-nb", B.brief);
      // one light tap on "Check my portfolio"
      gsap.set("#@@-cur", { x: __CX0__, y: __CY0__ });
      tl.to("#@@-cur", { opacity: 1, x: __CX1__, y: __CY1__, duration: Math.min(0.55, B.tap - B.cursor), ease: "power2.inOut" }, B.cursor);
      tl.to("#@@-cur", { scale: 0.88, duration: 0.09 }, B.tap - 0.05);
      tl.to("#@@-cur", { scale: 1, duration: 0.2, ease: "back.out(2)" }, B.tap + 0.04);
      gsap.set("#@@-rip", { scale: 0.4 });
      tl.to("#@@-rip", { opacity: 0.9, duration: 0.03 }, B.tap);
      tl.to("#@@-rip", { scale: 1.8, duration: 0.5, ease: "power2.out" }, B.tap);
      tl.to("#@@-rip", { opacity: 0, duration: 0.35 }, B.tap + 0.15);
      tl.to("#@@-flash", { opacity: 0.4, duration: 0.08 }, B.tap);
      tl.to("#@@-flash", { opacity: 0, duration: 0.45 }, B.tap + 0.1);
      tl.to("#@@-r1", { scale: 0.97, duration: 0.09 }, B.tap);
      tl.to("#@@-r1", { scale: 1, duration: 0.3, ease: "power2.out" }, B.tap + 0.09);
      tl.to("#@@-cur", { opacity: 0, duration: 0.4 }, B.tap + 0.7);
      drift(tl, caps);"""
    js = js.replace("__CX0__", str(mx(800))).replace("__CY0__", str(my(640))).replace("__CX1__", str(mx(690))).replace("__CY1__", str(my(520)))
    return scene(sid, dur_of(sid), body, js)




# ------------------------------------------------------------------ Look C: editorial type, no panels
# The .cap boxes are invisible here (CSS_C gives them only a soft dark scrim): they carry the grow / shrink / float motion.
Y = looks.YELLOW


def _lines(text, size, maxw=800):
    """Greedy wrap for light type (about 0.5 em per character)."""
    if isinstance(text, list):
        return text
    out, cur = [], ""
    for w in text.split():
        if cur and (len(cur) + 1 + len(w)) * size * 0.5 > maxw:
            out.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    return out + [cur]


def _head(text, size=96, key=None, keycolor=None):
    """Large light headline, one div per line; `key` (default: the last word) is bold."""
    ls = _lines(text, size)
    key = key or ls[-1].split()[-1]
    rows = []
    for i, l in enumerate(ls):
        w = l.split(" ")
        if i == len(ls) - 1 or key in w:
            j = max(k for k, x in enumerate(w) if x.strip(".,?!") == key.strip(".,?!")) if any(x.strip(".,?!") == key.strip(".,?!") for x in w) else len(w) - 1
            col = f' style="color:{keycolor}"' if keycolor else ""
            tail = w[j].rstrip(".,?!"); punct = w[j][len(tail):]
            w[j] = f"<b{col}>{tail}</b>{punct}"
        rows.append(f'<div class="h" style="font-size:{size}px;white-space:nowrap">{" ".join(w)}</div>')
    return "".join(rows)


def _kick(text, big=False, rid="glow", extra=""):
    """Small-caps label with a soft yellow glow that pulses behind it."""
    return (f'<div style="position:relative;height:{34 if big else 28}px"><div id="@@-{rid}" style="position:absolute;left:-14px;top:-4px;width:300px;height:50px;'
            f'border-radius:25px;background:radial-gradient(closest-side, rgba(255,210,122,0.5), rgba(255,210,122,0))"></div>'
            f'<div class="k" {extra} style="position:relative;{"font-size:34px;" if big else ""}">{text}</div></div>')


HL = "border-bottom:1px solid rgba(255,255,255,0.85)"


def scene_drag_drop_file_c(sid, sc):
    hdr = capsule(sid, "@@-h", 64, 316, 824, 262, f'<div style="width:100%;padding-left:16px">{_kick("Step " + str(sc["step"]))}<div style="margin-top:20px">{_head(sc["title"])}</div></div>')
    dz = capsule(sid, "@@-dz", 64, 590, 824, 92,
                 '<div id="@@-ring" style="position:absolute;left:16px;right:16px;bottom:8px;height:0;border-bottom:2px dashed rgba(255,255,255,0.7)"></div>'
                 f'<div id="@@-hint" class="body" style="position:absolute;left:0;right:0;text-align:center;opacity:.8">{sc["drop_hint"]}</div>'
                 f'<div id="@@-filedone" style="position:absolute;left:60px;top:14px;height:64px;padding:0 22px;border-radius:32px;background:rgba(0,0,0,0.55);display:flex;align-items:center;gap:12px;opacity:0">{FILE}<span class="body" style="font-size:36px">{sc["file_name"]}</span></div>'
                 f'<div id="@@-photodone" style="position:absolute;left:340px;top:4px;width:84px;height:84px;opacity:0">{PHOTO}</div>')
    rows = "".join(capsule(sid, f"@@-r{i + 1}", 64, 690 + 66 * i, 824, 62,
                           f'<div style="display:flex;align-items:center;justify-content:space-between;width:100%;height:62px;padding:0 14px;{HL}">'
                           f'<span class="body">{lab}</span><div class="dot" id="@@-d{i + 1}" style="width:44px;height:44px">{CHECK}</div></div>')
                   for i, lab in enumerate(sc["rows"]))
    drag = (f'<div id="@@-file" style="position:absolute;left:600px;top:800px;height:64px;padding:0 22px;border-radius:32px;background:rgba(0,0,0,0.55);'
            f'display:flex;align-items:center;gap:12px;opacity:0">{FILE}<span class="body" style="font-size:36px">{sc["file_name"]}</span></div>'
            f'<div id="@@-photo" style="position:absolute;left:700px;top:840px;width:84px;height:84px;opacity:0">{PHOTO}</div>'
            f'<div id="@@-cur1" style="position:absolute;left:700px;top:830px;opacity:0">{CURSOR}</div>'
            f'<div id="@@-cur2" style="position:absolute;left:760px;top:880px;opacity:0">{CURSOR}</div>')
    body = "\n".join([hdr, dz, rows, drag])
    js = """      const caps = ["@@-h", "@@-dz", "@@-r1", "@@-r2", "@@-r3", "@@-r4"];
      caps.forEach(hide);
      gsap.set(["#@@-file", "#@@-photo", "#@@-cur1", "#@@-cur2"], { x: 0, y: 0 });
      grow(tl, "@@-h", 0); grow(tl, "@@-dz", 0.14);
      pulse(tl, "#@@-glow", 0.35, 0.45, 1.3);
      tl.to(["#@@-file", "#@@-cur1"], { opacity: 1, duration: 0.2 }, B.file0);
      tl.to("#@@-file", { x: -476, y: -196, duration: B.file_drop - B.file0 - 0.25, ease: "power2.inOut" }, B.file0 + 0.2);
      tl.to("#@@-cur1", { x: -452, y: -200, duration: B.file_drop - B.file0 - 0.25, ease: "power2.inOut" }, B.file0 + 0.2);
      tl.to("#@@-ring", { borderColor: "#FFD27A", duration: 0.2 }, B.file_drop - 0.3);
      tl.to("#@@-file", { opacity: 0, scale: 0.85, duration: 0.14 }, B.file_drop);
      tl.to("#@@-hint", { opacity: 0, duration: 0.1 }, B.file_drop);
      tl.to("#@@-cur1", { opacity: 0, duration: 0.2 }, B.file_drop + 0.1);
      gsap.set("#@@-filedone", { scale: 0.7 });
      tl.to("#@@-filedone", { opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.6)" }, B.file_drop);
      grow(tl, "@@-r1", B.row_product); tickOn(tl, "#@@-d1", B.row_product + 0.2);
      grow(tl, "@@-r2", B.row_website); tickOn(tl, "#@@-d2", B.row_website + 0.2);
      tl.to(["#@@-photo", "#@@-cur2"], { opacity: 1, duration: 0.2 }, B.photo0);
      tl.to("#@@-photo", { x: -316, y: -246, duration: B.photo_drop - B.photo0 - 0.25, ease: "power2.inOut" }, B.photo0 + 0.2);
      tl.to("#@@-cur2", { x: -296, y: -239, duration: B.photo_drop - B.photo0 - 0.25, ease: "power2.inOut" }, B.photo0 + 0.2);
      tl.to("#@@-photo", { opacity: 0, scale: 0.85, duration: 0.14 }, B.photo_drop);
      tl.to("#@@-cur2", { opacity: 0, duration: 0.2 }, B.photo_drop + 0.1);
      gsap.set("#@@-photodone", { scale: 0.7 });
      tl.to("#@@-photodone", { opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.6)" }, B.photo_drop);
      grow(tl, "@@-r3", B.row_image); tickOn(tl, "#@@-d3", B.row_image + 0.2);
      grow(tl, "@@-r4", B.row_audience); tickOn(tl, "#@@-d4", B.row_audience + 0.2);
      drift(tl, caps);
      exitAll(tl, caps);"""
    return scene(sid, dur_of(sid), body, js)


def scene_command_stats_c(sid, sc):
    st = sc["status"]
    hdr = capsule(sid, "@@-h", 64, 310, 824, 380,
                  f'<div style="width:100%;padding-left:16px">{_kick("Step " + str(sc["step"]))}<div style="margin-top:16px">{_head(sc["title"])}</div>'
                  f'<div style="position:relative;height:50px;margin-top:10px;font-size:38px;font-weight:300">'
                  f'<span id="@@-st1" style="position:absolute;left:0;top:0;white-space:nowrap;color:{Y}">{st[0]}</span>'
                  f'<span id="@@-st2" style="position:absolute;left:0;top:0;white-space:nowrap;opacity:0">{st[1]}</span>'
                  f'<span id="@@-st3" style="position:absolute;left:0;top:0;white-space:nowrap;opacity:0">{st[2]}</span></div>'
                  f'<div style="display:flex;align-items:center;height:116px;margin-top:14px;margin-right:16px;{HL};border-top:1px solid rgba(255,255,255,0.85)">'
                  '<div class="body" style="flex:1;font-size:36px;line-height:1.2;padding-right:12px"><span id="@@-typed"></span><span class="caret" id="@@-caret"></span></div>'
                  f'<div class="send" id="@@-send" style="width:52px;height:52px">{SEND}</div></div>'
                  f'<div style="height:3px;margin-top:10px;margin-right:16px;background:rgba(255,255,255,0.25)"><div id="@@-arc" style="height:3px;background:{Y};transform-origin:0 50%;transform:scaleX(0)"></div></div></div>')
    menu = capsule(sid, "@@-menu", 64, 704, 380, 230,
                   '<div style="padding-left:20px;width:100%;display:flex;flex-direction:column;gap:6px">'
                   f'<div id="@@-m1" class="body" style="line-height:1.4">{sc["menu"][0]}</div>'
                   f'<div class="body" style="line-height:1.4;opacity:.6">{sc["menu"][1]}</div>'
                   f'<div class="body" style="line-height:1.4;opacity:.6">{sc["menu"][2]}</div></div>')

    def stat(i, left, w, num, label):
        bl = "border-left:1px solid rgba(255,255,255,0.85);" if i > 1 else ""
        return capsule(sid, f"@@-st{i}c", left, 704, w, 250,
                       f'<div style="width:100%;height:170px;{bl}text-align:center;display:flex;flex-direction:column;justify-content:center"><div id="@@-n{i}" class="h" style="font-size:96px;line-height:1">{num}</div>'
                       f'<div class="body" style="font-size:36px;margin-top:14px;white-space:nowrap">{label}</div></div>')
    _st = sc["stats"]
    stats = stat(1, 64, 261, "1", _st[0]["label"]) + stat(2, 345, 262, "1", _st[1]["label"]) + stat(3, 627, 261, "0", _st[2]["label"])
    body = "\n".join([hdr, menu, stats])
    js = """      const caps = ["@@-h", "@@-menu", "@@-st1c", "@@-st2c", "@@-st3c"];
      caps.forEach(hide);
      grow(tl, "@@-h", 0);
      pulse(tl, "#@@-glow", 0.35, 0.45, 0.9);
      const pr = { p: 0 };
      tl.to(pr, { p: 0.72, duration: B.fill_end - 0.4, ease: "power1.inOut", onUpdate() { SEL("#@@-arc").style.transform = "scaleX(" + pr.p + ")"; } }, 0.4);
      tl.to("#@@-st1", { opacity: 0, y: -10, duration: 0.18 }, B.hooks - 0.05);
      gsap.set(["#@@-st2", "#@@-st3"], { y: 10 });
      tl.to("#@@-st2", { opacity: 1, y: 0, duration: 0.22 }, B.hooks);
      tl.to("#@@-st2", { opacity: 0, y: -10, duration: 0.18 }, B.scripts - 0.05);
      tl.to("#@@-st3", { opacity: 1, y: 0, duration: 0.22 }, B.scripts);
      blink(tl, "#@@-caret", B.slash, B.send + 0.1);
      typeText(tl, SEL("#@@-typed"), "/", B.slash, B.slash + 0.08);
      grow(tl, "@@-menu", B.menu);
      tl.to("#@@-m1", { color: "#FFD27A", fontWeight: 700, duration: 0.15 }, B.pick - 0.2);
      shrink(tl, "@@-menu", B.pick, 0.3);
      typeText(tl, SEL("#@@-typed"), __CMD__, B.type0, B.type1);
      sendTap(tl, "#@@-send", B.send);
      grow(tl, "@@-st1c", B.hooks);
      const fl = { n: 0 };
      tl.to(fl, { n: 8, duration: 0.64, ease: "none", onUpdate() { const k = Math.floor(fl.n); SEL("#@@-n1").textContent = k >= 7 ? __FLIP__ : String(k + 1); } }, B.hooks + 0.1);
      bounce(tl, "#@@-n1", B.hooks + 0.74);
      grow(tl, "@@-st2c", B.scripts);
      const sc = { n: 0 };
      tl.to(sc, { n: __TICKS__, duration: 0.7, ease: "none", onUpdate() { SEL("#@@-n2").textContent = String(Math.max(1, Math.ceil(sc.n - 0.001))); } }, B.scripts + 0.12);
      for (let i = 0; i < __TICKS__; i++) bounce(tl, "#@@-n2", B.scripts + 0.14 + 0.14 * i);
      grow(tl, "@@-st3c", B.shots);
      const sh = { n: 0 };
      tl.to(sh, { n: __COUNT__, duration: 0.45, ease: "power2.out", onUpdate() { SEL("#@@-n3").textContent = String(Math.round(sh.n)); } }, B.shots + 0.1);
      bounce(tl, "#@@-n3", B.shots + 0.55);
      drift(tl, caps);
      exitAll(tl, ["@@-h", "@@-st1c", "@@-st2c", "@@-st3c"], 0.3, 0.26);"""
    js = (js.replace("__CMD__", json.dumps(sc["command"])).replace("__FLIP__", json.dumps(sc["stats"][0]["final"]))
          .replace("__TICKS__", str(sc["stats"][1]["final"])).replace("__COUNT__", str(sc["stats"][2]["final"])))
    return scene(sid, dur_of(sid), body, js)


def scene_toggles_c(sid, sc):
    hdr = capsule(sid, "@@-h", 64, 306, 824, 262, f'<div style="width:100%;padding-left:16px">{_kick("Step " + str(sc["step"]))}<div style="margin-top:20px">{_head(sc["title"])}</div></div>')
    rows = ""
    for i, x in enumerate(sc["toggles"]):
        rows += capsule(sid, f"@@-r{i + 1}", 64, 574 + 77 * i, 824, 72,
                        f'<div style="display:flex;align-items:center;justify-content:space-between;width:100%;height:72px;padding:0 14px;{HL}">'
                        f'<span class="body">{x["label"]}</span>'
                        f'<div id="@@-tr{i + 1}" style="width:96px;height:52px;border-radius:26px;background:rgba(255,255,255,0.3);position:relative;flex:none">'
                        f'<div id="@@-kn{i + 1}" style="position:absolute;left:4px;top:4px;width:44px;height:44px;border-radius:50%;background:#fff;box-shadow:0 3px 8px rgba(0,0,0,.45)"></div></div></div>')
    body = hdr + "\n" + rows
    js = """      const caps = ["@@-h", "@@-r1", "@@-r2", "@@-r3", "@@-r4", "@@-r5"];
      caps.forEach(hide);
      grow(tl, "@@-h", 0);
      B.rows.forEach((t, i) => grow(tl, "@@-r" + (i + 1), t));
      pulse(tl, "#@@-glow", 0.35, 0.45, 1.3);
      B.toggles.forEach((t, i) => {
        const n = i + 1;
        tl.to("#@@-kn" + n, { x: 44, duration: 0.32, ease: "back.out(1.4)" }, t);
        tl.to("#@@-tr" + n, { backgroundColor: "#FFD27A", duration: 0.3 }, t);
      });
      drift(tl, caps);
      exitAll(tl, caps);"""
    return scene(sid, dur_of(sid), body, js)


def scene_command_timeline_c(sid, sc):
    hdr = capsule(sid, "@@-h", 64, 306, 824, 262, f'<div style="width:100%;padding-left:16px">{_kick("Step " + str(sc["step"]))}<div style="margin-top:20px">{_head(sc["title"])}</div></div>')
    cmd = capsule(sid, "@@-c", 64, 576, 824, 84,
                  f'<div style="display:flex;align-items:center;width:100%;height:84px;padding:0 14px;{HL}">'
                  '<div class="body" style="flex:1;font-size:42px;font-weight:400"><span id="@@-typed"></span><span class="caret" id="@@-caret"></span></div>'
                  f'<div class="send" id="@@-send" style="width:56px;height:56px">{SEND}</div></div>')
    bars = ('<div style="position:relative;width:100%;height:100%">'
            '<div id="@@-b1" style="position:absolute;left:40px;top:34px;height:8px;width:300px;border-radius:4px;background:rgba(255,255,255,.6)"></div>'
            '<div id="@@-b2" style="position:absolute;left:352px;top:34px;height:8px;width:190px;border-radius:4px;background:rgba(255,255,255,.4)"></div>'
            f'<div id="@@-b3" style="position:absolute;left:40px;top:68px;height:8px;width:560px;border-radius:4px;background:{Y}"></div>'
            '<div id="@@-b4" style="position:absolute;left:106px;top:102px;height:8px;width:420px;border-radius:4px;background:rgba(255,255,255,.3)"></div>'
            '<div id="@@-head" style="position:absolute;left:40px;top:16px;width:3px;height:112px;background:#FFFFFF"></div></div>')
    tlc = capsule(sid, "@@-tl", 64, 672, 824, 150, bars)
    prog = capsule(sid, "@@-p", 64, 836, 824, 100,
                   '<div style="display:flex;align-items:center;gap:22px;width:100%;padding:0 14px">'
                   '<div style="flex:1;height:6px;background:rgba(255,255,255,.25)">'
                   f'<div id="@@-fill" style="width:100%;height:6px;background:{Y};transform-origin:0 50%"></div></div>'
                   '<div id="@@-pct" class="h" style="width:150px;text-align:right;font-size:48px">0%</div></div>')
    banner = capsule(sid, "@@-bn", 64, 672, 824, 150,
                     f'<div style="display:flex;align-items:center;gap:24px;padding-left:16px;width:100%"><div>{ICON_PLAY}</div>{_head(sc["finished"], 96, keycolor=Y)}</div>')
    chips = ""
    for i, (lab, l, t) in enumerate(zip(sc["chips"], (64, 486, 64, 486), (836, 836, 900, 900))):
        chips += capsule(sid, f"@@-k{i + 1}", l, t, 402, 60, f'<div class="body" style="width:100%;height:60px;line-height:58px;padding-left:14px;font-size:38px;{HL}">{lab}</div>')
    body = "\n".join([hdr, cmd, tlc, prog, banner, chips])
    js = """      const caps = ["@@-h", "@@-c", "@@-tl", "@@-p", "@@-bn", "@@-k1", "@@-k2", "@@-k3", "@@-k4"];
      caps.forEach(hide);
      gsap.set("#@@-fill", { scaleX: 0 });
      grow(tl, "@@-h", 0); grow(tl, "@@-c", 0.12);
      pulse(tl, "#@@-glow", 0.35, 0.45, 1.3);
      blink(tl, "#@@-caret", B.type0, B.send + 0.1);
      typeText(tl, SEL("#@@-typed"), __CMD__, B.type0, B.type1);
      sendTap(tl, "#@@-send", B.send);
      grow(tl, "@@-tl", B.run0 - 0.05); grow(tl, "@@-p", B.run0 + 0.08);
      const run = B.run1 - B.run0;
      tl.fromTo("#@@-head", { x: 0 }, { x: 700, duration: run, ease: "none" }, B.run0 + 0.2);
      tl.to("#@@-fill", { scaleX: 1, duration: run, ease: "none" }, B.run0 + 0.2);
      const pc = { n: 0 };
      tl.to(pc, { n: 100, duration: run, ease: "none", onUpdate() { SEL("#@@-pct").textContent = Math.round(pc.n) + "%"; } }, B.run0 + 0.2);
      shrink(tl, "@@-tl", B.banner - 0.12, 0.26); shrink(tl, "@@-p", B.banner - 0.12, 0.26);
      grow(tl, "@@-bn", B.banner);
      B.chips.forEach((t, i) => grow(tl, "@@-k" + (i + 1), t));
      drift(tl, caps);
      exitAll(tl, ["@@-h", "@@-c", "@@-bn", "@@-k1", "@@-k2", "@@-k3", "@@-k4"]);"""
    js = js.replace("__CMD__", json.dumps(sc["command"]))
    return scene(sid, dur_of(sid), body, js)


def scene_toolkit_c(sid, sc):
    t = sc["title"]
    hdr = capsule(sid, "@@-h", 64, 300, 824, 222,
                  f'<div style="width:100%;padding-left:16px"><div id="@@-mcp" class="k" style="font-size:34px;display:inline-block;transform-origin:0 50%">{sc["pill"]}</div>'
                  f'<div style="margin-top:12px">{_head(t, 84)}</div></div>')

    def tool(i, logo, name, job, top):
        return capsule(sid, f"@@-t{i}", 64, top, 824, 104,
                       f'<div style="display:flex;align-items:center;gap:22px;width:100%;height:104px;padding-left:4px;{HL}">'
                       f'<div class="lg" id="@@-lg{i}"><img src="assets/logos/{logo_file(logo)}" alt="{name} logo"/></div>'
                       f'<div><div class="body" style="font-weight:700;line-height:1.15;white-space:nowrap">{name}</div>'
                       f'<div class="body" style="font-size:36px;line-height:1.15;white-space:nowrap;opacity:.9">{job}</div></div></div>')
    tools = "".join(tool(i + 1, x["logo"], x["name"], x["job"], 524 + 108 * i) for i, x in enumerate(sc["tools"]))
    body = hdr + "\n" + tools
    js = """      const caps = ["@@-h", "@@-t1", "@@-t2", "@@-t3", "@@-t4"];
      caps.forEach(hide);
      gsap.set(["#@@-lg1", "#@@-lg2", "#@@-lg3", "#@@-lg4"], { scale: 0 });
      grow(tl, "@@-h", 0);
      B.tools.map((t, i) => ["@@-t" + (i + 1), "#@@-lg" + (i + 1), t]).forEach(([id, lg, t]) => {
        grow(tl, id, t);
        tl.to(lg, { scale: 1, duration: 0.4, ease: "back.out(2.2)" }, t + 0.14);
      });
      tl.to("#@@-mcp", { scale: 1.22, duration: 0.16, ease: "power2.out" }, B.mcp);
      tl.to("#@@-mcp", { scale: 1, duration: 0.32, ease: "back.out(2)" }, B.mcp + 0.16);
      drift(tl, caps);
      exitAll(tl, caps);"""
    return scene(sid, dur_of(sid), body, js)


def scene_end_card_c(sid, sc):
    hdr = capsule(sid, "@@-h", 64, 308, 824, 214, f'<div style="width:100%;padding-left:16px">{_head(sc["headline"], 96, key=sc["highlight"], keycolor=Y)}</div>')
    chev = '<svg width="24" height="38" viewBox="0 0 22 34" fill="none"><path d="M4 4l14 13L4 30" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    rows = "".join(capsule(sid, f"@@-r{i + 1}", 64, 530 + 92 * i, 824, 84,
                           f'<div style="display:flex;align-items:center;justify-content:space-between;width:100%;height:84px;padding:0 14px;{HL}">'
                           f'<span class="body" style="font-size:44px">{x["label"]}</span>{chev}</div>') for i, x in enumerate(sc["rows"]))
    nb = capsule(sid, "@@-nb", 64, 826, 824, 120,
                 f'<div class="body" style="width:100%;padding:0 30px;line-height:1.25;text-align:center;text-wrap:balance">{sc["closing"]}</div>')
    extra = (f'<div id="@@-flash" style="position:absolute;left:64px;top:530px;width:824px;height:84px;background:{Y};opacity:0"></div>'
             f'<div id="@@-cur" style="position:absolute;left:0;top:0;opacity:0">{CURSOR}</div>'
             f'<div id="@@-rip" style="position:absolute;left:668px;top:542px;width:60px;height:60px;border-radius:50%;border:4px solid {Y};opacity:0"></div>')
    body = "\n".join([hdr, rows, nb, extra])
    js = """      const caps = ["@@-h", "@@-r1", "@@-r2", "@@-r3", "@@-nb"];
      hide("@@-h"); hide("@@-nb");
      grow(tl, "@@-h", 0);
      rise(tl, "@@-r1", B.row1); rise(tl, "@@-r2", B.row2); rise(tl, "@@-r3", B.row3);
      grow(tl, "@@-nb", B.brief);
      gsap.set("#@@-cur", { x: 800, y: 694 });
      tl.to("#@@-cur", { opacity: 1, x: 690, y: 574, duration: Math.min(0.55, B.tap - B.cursor), ease: "power2.inOut" }, B.cursor);
      tl.to("#@@-cur", { scale: 0.88, duration: 0.09 }, B.tap - 0.05);
      tl.to("#@@-cur", { scale: 1, duration: 0.2, ease: "back.out(2)" }, B.tap + 0.04);
      gsap.set("#@@-rip", { scale: 0.4 });
      tl.to("#@@-rip", { opacity: 0.9, duration: 0.03 }, B.tap);
      tl.to("#@@-rip", { scale: 1.8, duration: 0.5, ease: "power2.out" }, B.tap);
      tl.to("#@@-rip", { opacity: 0, duration: 0.35 }, B.tap + 0.15);
      tl.to("#@@-flash", { opacity: 0.4, duration: 0.08 }, B.tap);
      tl.to("#@@-flash", { opacity: 0, duration: 0.45 }, B.tap + 0.1);
      tl.to("#@@-r1", { scale: 0.97, duration: 0.09 }, B.tap);
      tl.to("#@@-r1", { scale: 1, duration: 0.3, ease: "power2.out" }, B.tap + 0.09);
      tl.to("#@@-cur", { opacity: 0, duration: 0.4 }, B.tap + 0.7);
      drift(tl, caps);"""
    return scene(sid, dur_of(sid), body, js)



CAP_GROUPS = []


def cap_y(line, t):
    """Caption top for a group starting at output time t in script line `line`: caption.y, unless a caption.overrides entry applies.
    Override {"line": N, "y": Y}: every group of line N sits at Y. With "until": "glide_end" (or "until_t": seconds) only the groups that start before that time do."""
    for o in C["caption"].get("overrides", []):
        if o["line"] != line:
            continue
        if "until" not in o and "until_t" not in o:
            return o["y"]                      # no `until`: the whole line
        lim = TM["glide"]["end"] if o.get("until") == "glide_end" and TM.get("glide") else o.get("until_t")
        if lim is not None and t < lim:
            return o["y"]
    return CAP_TOP


def captions(total):
    groups = []
    for ln in sorted(LINES):
        ws = LINES[ln]["words"]
        cur, gs = [], []
        for w in ws:
            cur.append(w)
            if len(cur) >= CAP_MAXW or re.search(r"[.?!,]$", w["w"]):
                gs.append(cur); cur = []
        if cur:
            gs.append(cur)
        if len(gs) > 1 and len(gs[-1]) == 1 and len(gs[-2]) < 3:
            last = gs.pop(); gs[-1] += last   # (gs[-2] += gs.pop() overwrote the wrong group and dropped words)
        line_end = LINES[ln]["offset"] + LINES[ln]["length"] - 0.10 + 0.05
        for gi, g in enumerate(gs):
            gend = gs[gi + 1][0]["t"] if gi + 1 < len(gs) else line_end
            groups.append(dict(start=g[0]["t"], end=round(gend, 3), words=g, y=cap_y(ln, g[0]["t"])))
    OUTLINE = C["caption"].get("style") == "outline"   # white text, dark outline, no pill
    OC, OPX = C["caption"].get("outline_color", "#0B0C10"), C["caption"].get("outline_px", 10)
    SHADOW = C["caption"].get("shadow", "0 3px 12px rgba(0,0,0,0.5)")
    POP = C["caption"].get("pop")   # {scale: 1.1, seconds: 0.2, reveal: true}: each word pops (bounce 1 -> scale -> 1); reveal: a word appears when it is spoken
    HL = C["caption"].get("highlight", "#FFD27A")
    extra = f"""
.cg {{ position: absolute; left: {BOX["x0"]}px; width: {BOX["x1"] - BOX["x0"]}px; top: {CAP_TOP}px; height: {CAP_H}px; text-align: center; }}
.cp {{ display: inline-block; height: {CAP_H}px; background: #101114; color: #FFFFFF; border-radius: 30px; padding: 0 30px;
  font-weight: 900; font-size: {CAP_SIZE}px; line-height: {CAP_H}px; letter-spacing: -0.01em; white-space: nowrap; }}
"""
    if OUTLINE:
        extra += f"""
.cp {{ background: none; border-radius: 0; padding: 0; color: #FFFFFF; paint-order: stroke fill; -webkit-text-stroke: {OPX}px {OC};
  text-shadow: {SHADOW}; font-family: 'Inter', sans-serif; }}
"""
    if POP:
        extra += ".w { display: inline-block; transform-origin: 50% 60%; margin: 0 0.07em; }\n"
    html, js = [], []
    for gi, g in enumerate(groups):
        ws = "".join(f'<span class="w" id="cap-{gi}-{wi}">{w["w"]}</span> ' for wi, w in enumerate(g["words"])).rstrip()
        html.append(f'    <div class="cg" id="cap-g{gi}"' + (f' style="top:{g["y"]}px"' if g["y"] != CAP_TOP else "") + f'><span class="cp">{ws}</span></div>')
        js.append(f'      gsap.set("#cap-g{gi}", {{ autoAlpha: 0 }});')
        js.append(f'      tl.set("#cap-g{gi}", {{ autoAlpha: 1 }}, {g["start"]});')
        js.append(f'      tl.set("#cap-g{gi}", {{ autoAlpha: 0 }}, {max(g["start"] + 0.1, g["end"])});')
        for wi, w in enumerate(g["words"]):
            t_on = w["t"]
            t_off = g["words"][wi + 1]["t"] if wi + 1 < len(g["words"]) else g["end"]
            js.append(f'      tl.fromTo("#cap-{gi}-{wi}", {{ color: "#FFFFFF" }}, {{ color: "{HL}", duration: 0.05 }}, {t_on});')
            if POP:
                ps, pd = POP.get("scale", 1.1), POP.get("seconds", 0.2)
                if POP.get("reveal", True):
                    js.append(f'      gsap.set("#cap-{gi}-{wi}", {{ opacity: 0 }});')
                    js.append(f'      tl.set("#cap-{gi}-{wi}", {{ opacity: 1 }}, {t_on});')
                js.append(f'      tl.fromTo("#cap-{gi}-{wi}", {{ scale: 1 }}, {{ scale: {ps}, duration: {pd / 2:.3f}, ease: "power2.out" }}, {t_on});')
                js.append(f'      tl.to("#cap-{gi}-{wi}", {{ scale: 1, duration: {pd / 2:.3f}, ease: "power2.in" }}, {t_on + pd / 2:.3f});')
            js.append(f'      tl.to("#cap-{gi}-{wi}", {{ color: "#FFFFFF", duration: 0.05 }}, {max(t_on + 0.1, t_off - 0.02)});')
    CAPS["cap"] = []
    CAP_GROUPS[:] = [dict(id=f"cap-g{gi}", start=g["start"], end=max(g["start"] + 0.1, g["end"]), y=g["y"], text=" ".join(w["w"] for w in g["words"])) for gi, g in enumerate(groups)]
    return scene("cap", total, "\n".join(html), "\n".join(js), extra)



# ------------------------------------------------------------------ brief-to-ad scene variants (look D)
ICON_DOC = IC('<path d="M14 6h16l10 10v30H14z"/><path d="M30 6v10h10"/>')


def scene_drag_drop_single(sid, sc):
    """drag-drop-file with `single_file: true`: one plain file goes into the drop zone, then a tick. No rows, no photo."""
    ttl = (f'<span class="sp">Step {sc["step"]}</span>' if sc.get("step") else "")
    hdr = capsule(sid, "@@-h", 64, 320, 824, 190,
                  f'<div style="display:flex;align-items:center;gap:26px;padding-left:44px">{ico(ICON_UPLOAD, "@@-glow")}'
                  f'<div>{ttl}<div class="lbl" style="font-size:44px;margin-top:{12 if ttl else 0}px;white-space:nowrap">{sc["title"]}</div></div></div>')
    dz = capsule(sid, "@@-dz", 64, 530, 824, 160,
                 f'<div id="@@-ring" style="position:absolute;left:16px;top:16px;right:16px;bottom:16px;border-radius:64px;border:3px dashed rgba(255,184,77,0.55)"></div>'
                 f'<div id="@@-hint" class="lbl" style="position:absolute;left:0;right:0;text-align:center;font-size:34px;opacity:.75">{sc["drop_hint"]}</div>'
                 f'<div id="@@-filedone" style="position:absolute;left:60px;top:{_n((dys(160) - 64) / 2)}px;height:64px;padding:0 24px;border-radius:32px;background:#1A1D26;display:flex;align-items:center;gap:12px;opacity:0">{FILE}<span class="lbl" style="font-size:30px">{sc["file_name"]}</span></div>'
                 f'<div class="dot" id="@@-d1" style="position:absolute;right:56px;top:{_n((dys(160) - 56) / 2)}px">{CHECK}</div>')
    dzr = next(c for c in CAPS[sid] if c["id"].endswith("-dz"))
    f0 = (mx(600), my(800)); c1 = (mx(700), my(830)); fe = (dzr["left"] + 60, dzr["top"] + (dzr["h"] - 64) / 2)
    TW = dict(file=(_n(fe[0] - f0[0]), _n(fe[1] - f0[1])), cur1=(_n(fe[0] + 124 - c1[0]), _n(fe[1] + 26 - c1[1])))
    drag = (f'<div id="@@-file" style="position:absolute;left:{f0[0]}px;top:{f0[1]}px;height:64px;padding:0 24px;border-radius:32px;background:#1A1D26;border:1px solid rgba(255,255,255,0.18);'
            f'display:flex;align-items:center;gap:12px;opacity:0">{FILE}<span class="lbl" style="font-size:{fpx(30)}px">{sc["file_name"]}</span></div>'
            f'<div id="@@-cur1" style="position:absolute;left:{c1[0]}px;top:{c1[1]}px;opacity:0">{CURSOR}</div>')
    body = "\n".join([hdr, dz, drag])
    js = """      const caps = ["@@-h", "@@-dz"];
      caps.forEach(hide);
      gsap.set(["#@@-file", "#@@-cur1"], { x: 0, y: 0 });
      grow(tl, "@@-h", 0); grow(tl, "@@-dz", 0.14);
      pulse(tl, "#@@-glow", 0.55, 0.45, 1.3);
      tl.to(["#@@-file", "#@@-cur1"], { opacity: 1, duration: 0.2 }, B.file0);
      tl.to("#@@-file", { x: __FX__, y: __FY__, duration: B.file_drop - B.file0 - 0.25, ease: "power2.inOut" }, B.file0 + 0.2);
      tl.to("#@@-cur1", { x: __C1X__, y: __C1Y__, duration: B.file_drop - B.file0 - 0.25, ease: "power2.inOut" }, B.file0 + 0.2);
      tl.to("#@@-ring", { borderColor: "#FFB84D", duration: 0.2 }, B.file_drop - 0.3);
      tl.to("#@@-file", { opacity: 0, scale: 0.85, duration: 0.14 }, B.file_drop);
      tl.to("#@@-hint", { opacity: 0, duration: 0.1 }, B.file_drop);
      tl.to("#@@-cur1", { opacity: 0, duration: 0.2 }, B.file_drop + 0.1);
      gsap.set("#@@-filedone", { scale: 0.7 });
      tl.to("#@@-filedone", { opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.6)" }, B.file_drop);
      tickOn(tl, "#@@-d1", B.tick);
      drift(tl, caps);
      exitAll(tl, caps);"""
    for k, v in (("__FX__", TW["file"][0]), ("__FY__", TW["file"][1]), ("__C1X__", TW["cur1"][0]), ("__C1Y__", TW["cur1"][1])):
        js = js.replace(k, str(v))
    return scene(sid, dur_of(sid), body, js)


def scene_toolkit_together(sid, sc):
    """toolkit with `together: true` (or no `pill`): a small caption, then the four supplied logos appear together, evenly spaced. No pill."""
    cw = sc.get("cap_w", 276)                   # optional caption width and size (defaults = the original 276 px, 32 px); centred on the tiles
    cap = capsule(sid, "@@-h", 64 + (824 - cw) // 2, 360, cw, sc.get("cap_h", 88),
                  f'<div class="lbl" style="width:100%;text-align:center;font-size:{sc.get("cap_size", 32)}px">{sc["caption"]}</div>')

    def tile(i, logo, name, left):
        return capsule(sid, f"@@-t{i}", left, 480, 188, 196,
                       f'<div style="display:flex;flex-direction:column;align-items:center;gap:10px;width:100%">'
                       f'<div class="lg" id="@@-lg{i}"><img src="assets/logos/{logo_file(logo)}" alt="{name} logo"/></div>'
                       f'<div class="lbl" style="font-size:26px;white-space:nowrap">{name}</div></div>', r=70)
    tiles = "".join(tile(i + 1, x["logo"], x["name"], 64 + 212 * i) for i, x in enumerate(sc["tools"]))
    body = cap + "\n" + tiles
    js = """      const caps = ["@@-h", "@@-t1", "@@-t2", "@@-t3", "@@-t4"];
      caps.forEach(hide);
      gsap.set(["#@@-lg1", "#@@-lg2", "#@@-lg3", "#@@-lg4"], { scale: 0 });
      grow(tl, "@@-h", B.caption);
      ["@@-t1", "@@-t2", "@@-t3", "@@-t4"].forEach((id, i) => {          // all four at once, the same instant
        grow(tl, id, B.tiles);
        tl.to("#@@-lg" + (i + 1), { scale: 1, duration: 0.4, ease: "back.out(2.2)" }, B.tiles + 0.14);
      });
      drift(tl, caps);
      exitAll(tl, caps);"""
    return scene(sid, dur_of(sid), body, js)


def scene_idle_brief(sid, sc):
    """The brief sits idle: a document capsule with an idle status, three chips (Editor, Studio, Shoot) on their spoken words, then a waiting capsule."""
    doc = capsule(sid, "@@-h", 64, 320, 824, 190,
                  f'<div style="display:flex;align-items:center;gap:26px;padding-left:44px;width:100%">{ico(ICON_DOC, "@@-glow")}'
                  f'<div><div class="lbl" style="font-size:{sc.get("title_size", 44)}px;white-space:nowrap">{sc["title"]}</div>'
                  f'<div style="display:flex;align-items:center;gap:14px;margin-top:12px"><span id="@@-sd" style="width:20px;height:20px;border-radius:50%;background:#8A90A0;display:inline-block"></span>'
                  f'<span style="font-size:{sc.get("status_size", 32)}px;color:rgba(255,255,255,0.78)">{sc["status"]}</span></div></div></div>')

    def chip(i, label):
        return capsule(sid, f"@@-c{i}", 64 + 280 * (i - 1), 540, 264, 120,
                       f'<div style="display:flex;align-items:center;gap:16px;padding-left:30px"><span id="@@-wd{i}" style="width:22px;height:22px;border-radius:50%;background:{AMBER};display:inline-block"></span>'
                       f'<span class="lbl" style="font-size:{sc.get("chip_size", 34)}px">{label}</span></div>')
    chips = "".join(chip(i + 1, lab) for i, lab in enumerate(sc["chips"]))
    wait = capsule(sid, "@@-w", 64, 680, 824, 110,
                   f'<div class="lbl" style="width:100%;text-align:center;font-size:{sc.get("wait_size", 38)}px">{sc["waiting"]}'
                   f'<span id="@@-dt1">.</span><span id="@@-dt2">.</span><span id="@@-dt3">.</span></div>')
    body = "\n".join([doc, chips, wait])
    js = """      const caps = ["@@-h", "@@-c1", "@@-c2", "@@-c3", "@@-w"];
      caps.forEach(hide);
      grow(tl, "@@-h", 0);
      pulse(tl, "#@@-glow", 0.35, 0.35, 1.9);
      pulse(tl, "#@@-sd", 0.45, 0.55, 1.6);                                      // the idle dot breathes slowly
      B.chips.forEach((t, i) => { grow(tl, "@@-c" + (i + 1), t); pulse(tl, "#@@-wd" + (i + 1), 0.45, 0.55, 1.1 + 0.25 * i); });
      grow(tl, "@@-w", B.waiting);
      [1, 2, 3].forEach((n) => tl.fromTo("#@@-dt" + n, { opacity: 0.2 }, { opacity: 1, duration: 0.5, ease: "sine.inOut", repeat: NF(0, 1), yoyo: true }, B.waiting + 0.2 * n));
      if (B.idle != null) {                                                       // optional: the idle dot flashes amber and settles back to grey
        tl.fromTo("#@@-sd", { backgroundColor: "#FFB84D", scale: 2.2 }, { backgroundColor: "#8A90A0", scale: 1, duration: 0.9, ease: "power2.out" }, B.idle);
      }
      drift(tl, caps);
      exitAll(tl, caps);"""
    return scene(sid, dur_of(sid), body, js)


def scene_handoff_wait(sid, sc):
    """Line 2: three chips (Editor, Studio, Shoot) come in one by one, then a waiting bar fills under them. Default 824 x 180 at y 806."""
    def chip(i, label):
        return capsule(sid, f"@@-c{i}", 64 + 280 * (i - 1), 806, 264, 84,
                       f'<div style="display:flex;align-items:center;gap:14px;padding-left:28px"><span id="@@-wd{i}" style="width:20px;height:20px;border-radius:50%;background:{AMBER};display:inline-block"></span>'
                       f'<span class="lbl" style="font-size:{sc.get("size", 34)}px">{label}</span></div>')
    chips = "".join(chip(i + 1, lab) for i, lab in enumerate(sc["chips"]))
    bar = capsule(sid, "@@-b", 64, 902, 824, 84,
                  f'<div id="@@-fill" style="position:absolute;left:0;top:0;width:100%;height:100%;border-radius:999px;background:rgba(255,184,77,0.30);transform-origin:0 50%"></div>'
                  f'<div style="position:relative;display:flex;align-items:center;justify-content:space-between;width:100%;padding:0 {sc.get("pad", 36)}px">'
                  f'<span class="lbl" style="font-size:{sc.get("size", 34)}px;white-space:nowrap">{sc["handoff"]}</span>'
                  f'<span class="lbl" style="font-size:{sc.get("size", 34)}px;white-space:nowrap">{sc["more"]}</span>'
                  f'<span id="@@-live" class="lbl" style="font-size:{sc.get("size", 34)}px;white-space:nowrap;color:rgba(255,255,255,0.78)">{sc["live"]}</span></div>')
    body = "\n".join([chips, bar])
    js = """      const caps = ["@@-c1", "@@-c2", "@@-c3", "@@-b"];
      caps.forEach(hide);
      B.chips.forEach((t, i) => { grow(tl, "@@-c" + (i + 1), t); pulse(tl, "#@@-wd" + (i + 1), 0.45, 0.55, 0.9 + 0.2 * i); });
      grow(tl, "@@-b", B.bar);
      gsap.set("#@@-fill", { scaleX: 0.03 });
      tl.to("#@@-fill", { scaleX: 0.86, duration: Math.max(0.5, D - B.bar - 0.5), ease: "none" }, B.bar + 0.1);   // the wait keeps filling, never reaches the end
      tl.fromTo("#@@-live", { opacity: 0.45 }, { opacity: 1, duration: 0.45, ease: "sine.inOut", repeat: NF(0, 0.45), yoyo: true }, B.bar + 0.2);
      (B.push || []).forEach((t, i) => {            // optional push beats: the bar bounces, "going live" dims further each time
        tl.fromTo("#@@-fill", { backgroundColor: "rgba(255,184,77,0.62)" }, { backgroundColor: "rgba(255,184,77,0.30)", duration: 0.5, ease: "power2.out" }, t);   // the fill flashes: the wait just got longer
        tl.to("#@@-live", { color: "rgba(255,255,255," + (0.55 - 0.12 * i) + ")", duration: 0.3 }, t);
      });
      drift(tl, caps);
      exitAll(tl, caps, 0.4);"""
    return scene(sid, dur_of(sid), body, js)


def scene_brief_written(sid, sc):
    """Line 3: a brief card, a tick, then "three more handoffs" is crossed out and "an ad" follows. Default 824 x 450 at y 340."""
    card = capsule(sid, "@@-h", 64, 340, 824, 150,
                   f'<div style="display:flex;align-items:center;gap:26px;padding:0 36px 0 40px;width:100%">{ico(ICON_DOC, "@@-glow")}'
                   f'<div class="lbl" style="font-size:{sc.get("title_size", 42)}px;white-space:nowrap;flex:1">{sc["title"]}</div>'
                   f'<div class="dot" id="@@-d1">{CHECK}</div></div>')
    hand = capsule(sid, "@@-m", 64, 520, 824, 130,
                   f'<div style="width:100%;text-align:center"><span id="@@-t2" class="lbl" style="font-size:{sc.get("hand_size", 40)}px;white-space:nowrap;position:relative;display:inline-block">{sc["handoffs"]}'
                   f'<span id="@@-x" style="position:absolute;left:-2%;top:54%;width:104%;height:6px;border-radius:3px;background:{AMBER};transform-origin:0 50%"></span></span></div>')
    ad = capsule(sid, "@@-a", 64, 680, 824, 110,
                 f'<div class="lbl" style="width:100%;text-align:center;font-size:{sc.get("ad_size", 44)}px">{sc["ad"]}</div>')
    body = "\n".join([card, hand, ad])
    js = """      const caps = ["@@-h", "@@-m", "@@-a"];
      caps.forEach(hide);
      grow(tl, "@@-h", 0);
      pulse(tl, "#@@-glow", 0.35, 0.35, 1.5);
      tickOn(tl, "#@@-d1", B.tick); bounce(tl, "#@@-d1", B.tick);
      grow(tl, "@@-m", B.handoffs);
      gsap.set("#@@-x", { scaleX: 0 });
      tl.to("#@@-x", { scaleX: 1, duration: 0.4, ease: "power2.inOut" }, B.strike);
      tl.to("#@@-t2", { opacity: 0.55, duration: 0.3, ease: "sine.out" }, B.strike + 0.3);
      grow(tl, "@@-a", B.ad);
      drift(tl, caps);
      exitAll(tl, caps, 0.35);"""
    return scene(sid, dur_of(sid), body, js)


def scene_straight_through(sid, sc):
    """Line 4: the three role chips come in and are struck out, then the brief goes straight through one line and a finished ad comes out. Default 824 x 300 at y 310."""
    def chip(i, label):
        return capsule(sid, f"@@-c{i}", 64 + 280 * (i - 1), 310, 264, 84,
                       f'<div style="display:flex;align-items:center;gap:14px;padding-left:28px"><span id="@@-wd{i}" style="width:20px;height:20px;border-radius:50%;background:{AMBER};display:inline-block"></span>'
                       f'<span id="@@-l{i}" class="lbl" style="font-size:{sc.get("chip_size", 34)}px;position:relative;display:inline-block">{label}'
                       f'<span id="@@-k{i}" style="position:absolute;left:-3%;top:54%;width:106%;height:5px;border-radius:3px;background:{AMBER};transform-origin:0 50%"></span></span></div>')
    chips = "".join(chip(i + 1, lab) for i, lab in enumerate(sc["chips"]))
    main = capsule(sid, "@@-m", 64, 424, 824, 190,
                   f'<div style="display:flex;align-items:center;gap:22px;width:100%;padding:0 30px 0 {sc.get("pad", 36)}px">'
                   f'<span class="lbl" style="font-size:{sc.get("size", 40)}px;white-space:nowrap">{sc["title"]}</span>'
                   f'<div id="@@-trk" style="position:relative;flex:1;height:{sc.get("track", 14)}px;border-radius:{sc.get("track", 14) // 2}px;background:rgba(255,255,255,0.20);overflow:hidden">'
                   f'<div id="@@-fill" style="position:absolute;left:0;top:0;width:100%;height:100%;background:{AMBER};transform-origin:0 50%"></div>'
                   f'<div id="@@-sw" style="position:absolute;top:0;left:-30%;width:30%;height:100%;border-radius:7px;background:rgba(255,255,255,0.9);opacity:0"></div></div>'
                   f'<span id="@@-rl" class="lbl" style="font-size:{sc.get("size", 40)}px;white-space:nowrap">{sc["result"]}</span>'
                   f'<div class="dot" id="@@-d1">{CHECK}</div></div>')
    body = "\n".join([chips, main])
    js = """      const caps = ["@@-c1", "@@-c2", "@@-c3", "@@-m"];
      caps.forEach(hide);
      B.chips.forEach((t, i) => { grow(tl, "@@-c" + (i + 1), t); pulse(tl, "#@@-wd" + (i + 1), 0.45, 0.55, 0.9 + 0.2 * i); });
      gsap.set(["#@@-k1", "#@@-k2", "#@@-k3"], { scaleX: 0 });
      [1, 2, 3].forEach((n) => {                       // the old way is struck out and dims
        tl.to("#@@-k" + n, { scaleX: 1, duration: 0.3, ease: "power2.inOut" }, B.strike + 0.14 * (n - 1));
        tl.to("#@@-l" + n, { opacity: 0.5, duration: 0.3 }, B.strike + 0.14 * (n - 1) + 0.15);
      });
      grow(tl, "@@-m", B.main);
      gsap.set("#@@-fill", { scaleX: 0 }); gsap.set("#@@-rl", { opacity: 0.45 });
      tl.to("#@@-fill", { scaleX: 1, duration: Math.max(0.5, B.done - B.go), ease: "power1.inOut" }, B.go);   // the brief runs the whole line in one go
      tl.to("#@@-rl", { opacity: 1, duration: 0.3 }, B.done - 0.1);
      tickOn(tl, "#@@-d1", B.done); bounce(tl, "#@@-d1", B.done);
      tl.set("#@@-sw", { opacity: 1 }, B.done + 0.3);   // then a light keeps running straight along the line until the scene ends
      tl.fromTo("#@@-sw", { xPercent: 0 }, { xPercent: 430, duration: 0.8, ease: "power1.inOut", repeat: NF(0, 1.0), repeatDelay: 0.2 }, B.done + 0.3);
      drift(tl, caps);
      exitAll(tl, caps, 0.4);"""
    return scene(sid, dur_of(sid), body, js)


ICON_LINES = IC('<path d="M14 6h16l10 10v30H14z"/><path d="M30 6v10h10"/><path d="M20 28h14M20 36h14"/>')


def scene_send_any(sid, sc):
    """Line 5: three accepted formats (PDF, doc, message) as rows; each ticks on its spoken word. Default 824 x 400 at y 340."""
    _IC = {"page": ICON_LINES, "doc": ICON_DOC, "chat": ICON_CHAT}

    def row(i, label, icon, top):
        return capsule(sid, f"@@-r{i}", 64, top, 824, 120,
                       f'<div style="display:flex;align-items:center;gap:26px;width:100%;padding:0 36px 0 22px">{ico(_IC[icon])}'
                       f'<span class="lbl" style="font-size:{sc.get("size", 46)}px;flex:1">{label}</span><div class="dot" id="@@-d{i}">{CHECK}</div></div>')
    rows = "".join(row(i + 1, x["label"], x["icon"], 340 + 140 * i) for i, x in enumerate(sc["rows"]))
    fin = sc.get("finish")
    if fin:   # the three rows slide into one phone-shaped finished-ad card: a picture area and a short bar that holds the label (script words only)
        cw, ch = 394, 700
        pic = ('<div style="flex:1;border-radius:34px;position:relative;overflow:hidden;background:linear-gradient(165deg,rgba(255,184,77,0.62),rgba(255,184,77,0.14) 58%,rgba(255,255,255,0.10))">'
               '<div style="position:absolute;left:50%;top:21%;width:128px;height:128px;margin-left:-64px;border-radius:50%;background:rgba(255,255,255,0.88)"></div>'
               '<div style="position:absolute;left:0;right:0;bottom:0;height:34%;border-radius:50% 50% 0 0 / 90% 90% 0 0;background:rgba(5,6,10,0.42)"></div></div>')
        bar = (f'<div style="height:92px;border-radius:46px;background:#FFB84D;display:flex;align-items:center;justify-content:center">'
               f'<span class="lbl" style="font-size:{fin.get("size", 38)}px;font-weight:800;color:#05060A;white-space:nowrap">{fin["label"]}</span></div>')
        rows += "\n" + capsule(sid, "@@-c", 476 - cw // 2, 220, cw, ch,
                               f'<div style="display:flex;flex-direction:column;gap:18px;width:100%;height:100%;padding:22px;box-sizing:border-box">{pic}{bar}</div>', r=60)
        js = """      const caps = ["@@-r1", "@@-r2", "@@-r3", "@@-c"];
      caps.forEach(hide);
      B.rows.forEach((t, i) => grow(tl, "@@-r" + (i + 1), t));
      B.ticks.forEach((t, i) => { tickOn(tl, "#@@-d" + (i + 1), t); bounce(tl, "#@@-d" + (i + 1), t); tl.fromTo("#@@-r" + (i + 1), { borderColor: "rgba(255,184,77,0.9)" }, { borderColor: "rgba(255,255,255,0.09)", duration: 0.6, ease: "power2.out" }, t); });
      const cc = G["@@-c"];
      [1, 2, 3].forEach((i, k) => {                   // the rows slide into the card, shrinking as they go
        const id = "@@-r" + i, g = G[id], t = B.fin + 0.06 * k;
        tl.to("#" + id + "-ct", { opacity: 0, duration: 0.2, ease: "power2.in" }, t);
        tl.to("#" + id, { x: cc.cx - g.cx, y: cc.cy - g.cy, scaleX: 0.34, scaleY: 0.3, duration: 0.42, ease: "power3.in" }, t);
        tl.to("#" + id, { opacity: 0, duration: 0.08 }, t + 0.38);
      });
      grow(tl, "@@-c", B.card);
      drift(tl, caps);
      exitAll(tl, ["@@-c"], 0.26, 0.24);"""
        return scene(sid, dur_of(sid), rows, js)
    js = """      const caps = ["@@-r1", "@@-r2", "@@-r3"];
      caps.forEach(hide);
      B.rows.forEach((t, i) => grow(tl, "@@-r" + (i + 1), t));
      B.ticks.forEach((t, i) => { tickOn(tl, "#@@-d" + (i + 1), t); bounce(tl, "#@@-d" + (i + 1), t); tl.fromTo("#@@-r" + (i + 1), { borderColor: "rgba(255,184,77,0.9)" }, { borderColor: "rgba(255,255,255,0.09)", duration: 0.6, ease: "power2.out" }, t); });
      drift(tl, caps);
      exitAll(tl, caps, 0.4);"""
    return scene(sid, dur_of(sid), rows, js)


def scene_brief_to_ad_reveal(sid, sc):
    """Brief in, finished ad out: a header with a tick and the 9:16 tag, and a 9:16 frame taken from the avatar's own clip."""
    img = V3 / "assets" / "images" / "reveal-frame.jpg"
    fr = (f'<img src="assets/images/reveal-frame.jpg" alt="frame of the finished ad" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block"/>'
          if img.exists() else
          '<div style="position:absolute;inset:0;background:linear-gradient(160deg,#1B2030,#0B0E16)"></div>'
          '<div class="lbl" style="position:absolute;left:0;right:0;top:46%;text-align:center;font-size:28px;color:rgba(255,255,255,0.7)">avatar frame</div>')
    hdr = capsule(sid, "@@-h", 64, 310, 824, 110,
                  f'<div style="display:flex;align-items:center;gap:24px;width:100%;padding:0 40px 0 36px"><div class="dot" id="@@-d1">{CHECK}</div>'
                  f'<span class="lbl" style="font-size:44px;flex:1;white-space:nowrap">{sc["title"]}</span>'
                  f'<span class="sp spt" style="font-size:30px;flex:none;white-space:nowrap;padding:9px 24px 10px">{sc["tag"]}</span></div>')
    # the frame keeps its 288:510 shape: the largest one that fits the region under the header, centred in it
    rw, rh = dxs(824), dys(510)
    fh = _min(rh, rw * 510 / 288); fw = fh * 288 / 510
    frame = capsule(sid, "@@-f", _n(mx(476) - fw / 2), _n(my(440) + (rh - fh) / 2), _n(fw), _n(fh), fr, r=44, style="overflow:hidden", raw=True)
    body = hdr + "\n" + frame
    js = """      const caps = ["@@-h", "@@-f"];
      caps.forEach(hide);
      grow(tl, "@@-h", Math.max(0, B.frame - 0.1));
      grow(tl, "@@-f", B.frame + 0.06);
      tickOn(tl, "#@@-d1", B.done);
      bounce(tl, "#@@-d1", B.done);
      drift(tl, caps);
      exitAll(tl, caps);"""
    return scene(sid, dur_of(sid), body, js)


def scene_price_card(sid, sc):
    """price-card: one plain card (price, then two short lines), each shown at its spoken word. No sound effects. Rect [x, y, w, h], default 120, 300, 800, 250; the price and the two lines are stacked and centred.
    "toybox": true: an off-white rounded card with a soft shadow, the price in coral with a dark outline, and the two lines on one small yellow ribbon (swallow-tail ends).
    Colours come from scenes[].colors {card, price, price_outline, ribbon, ribbon_text}; sizes: price_size, line_size, ribbon_w."""
    x, y, w, h = sc.get("rect", [120, 300, 800, 250])
    if sc.get("toybox"):
        k = dict(card="#FFF6EC", price="#FF7A59", price_outline="#3A2418", ribbon="#FFC93C", ribbon_text="#3A2418"); k.update(sc.get("colors", {}))
        rw, ls = sc.get("ribbon_w", 520), sc.get("line_size", 36)
        inner = ('<div style="display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;width:100%">'
                 f'<div id="@@-price" style="font-size:{sc.get("price_size", 100)}px;font-weight:700;letter-spacing:-0.01em;line-height:1;color:{k["price"]};'
                 f'paint-order:stroke fill;-webkit-text-stroke:{sc.get("price_stroke", 9)}px {k["price_outline"]};opacity:0">{sc["price"]}</div>'
                 f'<div id="@@-rib" style="filter:drop-shadow(0 4px 6px rgba(58,36,24,0.28));opacity:0"><div style="width:{rw}px;padding:10px 0;background:{k["ribbon"]};color:{k["ribbon_text"]};'
                 f'clip-path:polygon(0 0,100% 0,calc(100% - 22px) 50%,100% 100%,0 100%,22px 50%);display:flex;flex-direction:column;align-items:center;gap:2px;'
                 f'font-size:{ls}px;font-weight:700;line-height:1.15;text-align:center">'
                 f'<div id="@@-l1" style="opacity:0">{sc["line1"]}</div><div id="@@-l2" style="opacity:0">{sc["line2"]}</div></div></div></div>')
        body = capsule(sid, "@@-card", x, y, w, h, inner, r=sc.get("radius", 56), float_=False,
                       style=f"background:{k['card']};border:3px solid {k['ribbon']};box-shadow:0 18px 40px rgba(58,36,24,0.30);")
        js = """      hide("@@-card");
      grow(tl, "@@-card", 0);
      tl.to("#@@-price", { opacity: 1, duration: 0.2 }, Math.max(B.price, 0.1));
      tl.fromTo("#@@-rib", { scale: 0.85 }, { scale: 1, opacity: 1, duration: 0.35, ease: "back.out(1.7)" }, Math.max(B.l1, 0.1));
      tl.to("#@@-l1", { opacity: 1, duration: 0.2 }, Math.max(B.l1, 0.1));
      tl.to("#@@-l2", { opacity: 1, duration: 0.2 }, Math.max(B.l2, 0.1));"""
        return scene(sid, dur_of(sid), body, js)
    inner = ('<div style="display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;width:100%">'
             f'<div id="@@-price" style="font-size:{sc.get("price_size", 96)}px;font-weight:900;letter-spacing:-0.02em;line-height:1;color:{AMBER};opacity:0">{sc["price"]}</div>'
             f'<div id="@@-l1" style="font-size:{sc.get("line_size", 40)}px;font-weight:700;letter-spacing:-0.01em;line-height:1.1;text-align:center;opacity:0">{sc["line1"]}</div>'
             f'<div id="@@-l2" style="font-size:{sc.get("line_size", 40)}px;font-weight:700;letter-spacing:-0.01em;line-height:1.1;text-align:center;opacity:0">{sc["line2"]}</div></div>')
    body = capsule(sid, "@@-card", x, y, w, h, inner, float_=False)
    js = """      hide("@@-card");
      grow(tl, "@@-card", 0);
      tl.to("#@@-price", { opacity: 1, duration: 0.2 }, Math.max(B.price, 0.1));
      tl.to("#@@-l1", { opacity: 1, duration: 0.2 }, Math.max(B.l1, 0.1));
      tl.to("#@@-l2", { opacity: 1, duration: 0.2 }, Math.max(B.l2, 0.1));"""
    return scene(sid, dur_of(sid), body, js)


def scene_sparkles(sid, sc):
    """sparkles: two or three tiny four-point stars that scale in, twinkle gently (no flashing) and fade out. items: [{x, y, size, delay}] in output px (x, y = centre);
    colours from scenes[].colors {a, b} (default product yellow and off-white). Nothing but the stars: no box, no sound."""
    items = sc["items"]
    pad = 40
    x0 = min(i["x"] - i.get("size", 40) / 2 for i in items) - pad; y0 = min(i["y"] - i.get("size", 40) / 2 for i in items) - pad
    x1 = max(i["x"] + i.get("size", 40) / 2 for i in items) + pad; y1 = max(i["y"] + i.get("size", 40) / 2 for i in items) + pad
    cols = [sc.get("colors", {}).get("a", "#FFC93C"), sc.get("colors", {}).get("b", "#FFF6EC")]
    star = ('<svg viewBox="-50 -50 100 100" width="{s}" height="{s}" style="position:absolute;left:{l}px;top:{t}px;overflow:visible">'
            '<path d="M0 -48 C4 -14 14 -4 48 0 C14 4 4 14 0 48 C-4 14 -14 4 -48 0 C-14 -4 -4 -14 0 -48Z" fill="{c}" stroke="#3A2418" stroke-width="5" stroke-linejoin="round"/></svg>')
    inner = "".join(f'<div id="@@-st{n}" style="position:absolute;left:0;top:0;opacity:0">' + star.format(s=i.get("size", 40), l=int(i["x"] - x0 - i.get("size", 40) / 2),
                    t=int(i["y"] - y0 - i.get("size", 40) / 2), c=cols[n % 2]) + "</div>" for n, i in enumerate(items))
    body = capsule(sid, "@@-c", int(x0), int(y0), int(x1 - x0), int(y1 - y0), f'<div style="position:relative;width:100%;height:100%">{inner}</div>',
                   r=0, float_=False, style="background:none;border:none;box-shadow:none;")
    js = 'gsap.set("#@@-c", { opacity: 1 });\n'
    for n, i in enumerate(items):
        d = i.get("delay", 0.0) + 0.1
        js += (f'      gsap.set("#@@-st{n}", {{ transformOrigin: "{int(i["x"] - x0)}px {int(i["y"] - y0)}px" }});\n'
               f'      tl.fromTo("#@@-st{n}", {{ opacity: 0, scale: 0.2, rotation: -20 }}, {{ opacity: 1, scale: 1, rotation: 0, duration: 0.35, ease: "back.out(2)" }}, {d});\n'
               f'      tl.to("#@@-st{n}", {{ scale: 0.82, duration: 0.25, ease: "sine.inOut", yoyo: true, repeat: 1 }}, {d + 0.35});\n'
               f'      tl.to("#@@-st{n}", {{ opacity: 0, scale: 0.3, duration: 0.3, ease: "power2.in" }}, {d + 0.9});\n')
    return scene(sid, dur_of(sid), body, js)


def scene_text_overlay(sid, sc):
    """text-overlay: one short line of small text in a dark pill, faded in at the start of its window. Rect [x, y, w, h]; `size` is the font size in px."""
    x, y, w, h = sc.get("rect", [260, 1340, 560, 60])
    inner = f'<div style="width:100%;text-align:center;font-size:{sc.get("size", 27)}px;font-weight:600;letter-spacing:0">{sc["text"]}</div>'
    body = capsule(sid, "@@-t", x, y, w, h, inner, float_=False)
    js = """      gsap.set("#@@-t", { opacity: 0 });
      tl.to("#@@-t", { opacity: 1, duration: 0.3 }, 0.1);"""
    return scene(sid, dur_of(sid), body, js)


TYPES = {"sparkles": scene_sparkles, "price-card": scene_price_card, "text-overlay": scene_text_overlay, "drag-drop-file": scene_drag_drop_file, "command-stats": scene_command_stats, "toggles": scene_toggles,
         "command-timeline": scene_command_timeline, "toolkit": scene_toolkit, "end-card": scene_end_card,
         "idle-brief": scene_idle_brief, "brief-to-ad-reveal": scene_brief_to_ad_reveal,
         "handoff-wait": scene_handoff_wait, "brief-written": scene_brief_written,
         "straight-through": scene_straight_through, "send-any": scene_send_any}
hosts = []
for sc in SC:  # brief-to-ad-reveal: a frame from the avatar's own base video (nothing generated)
    if sc["type"] == "brief-to-ad-reveal" and (V3 / "assets" / "base.mp4").exists():
        (V3 / "assets" / "images").mkdir(parents=True, exist_ok=True)
        cfgmod.sh(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(round(trig(sc["triggers"]["frame"]), 2)), "-i", str(V3 / "assets" / "base.mp4"),
                   "-frames:v", "1", "-vf", "scale=540:960", "-q:v", "3", str(V3 / "assets" / "images" / "reveal-frame.jpg")])
HIDES_AVATAR = {t: False for t in TYPES}   # every scene type is translucent capsules above the head; none covers the avatar (a scene may set hides_avatar itself)
# Free width and height. Per scene type (and option variant) the allowed size as fractions of the default rectangle: (min_kx, min_ky, max_kx, max_ky).
# Below the minimum or above the maximum the scene is clamped (never distorted). Types without a free layout are fixed at their default size.
FREE_LOOKS = ("A", "B", "D")               # Look C has its own editorial layouts (scene_*_c): default size only
# (min_kx, min_ky, max_kx, max_ky) as fractions of each type's default rectangle. Minimums come from a sweep at 0.6 / 0.7 / 0.8 of the default:
# below them text clips or wraps into a neighbour (toolkit pill names, the typed command, stat labels). Maximums are 1.5 of the default, never above the frame.
MINMAX = {"idle-brief": (0.6, 0.6, 1.5, 1.5), "drag-drop-file": (0.7, 0.6, 1.5, 1.5), "brief-to-ad-reveal": (0.6, 0.5, 1.5, 1.5),
          "toolkit": (0.9, 0.7, 1.5, 1.5), "end-card": (0.7, 0.9, 1.5, 1.5), "command-timeline": (0.7, 0.6, 1.5, 1.5),
          "command-stats": (0.8, 0.8, 1.5, 1.5), "handoff-wait": (0.8, 0.8, 1.5, 1.5), "brief-written": (0.8, 0.8, 1.5, 1.5),
          "straight-through": (0.8, 0.8, 1.5, 1.5), "send-any": (0.8, 0.9, 1.5, 1.5)}
for _t in TYPES:
    MINMAX.setdefault(_t, (0.6, 0.6, 1.5, 1.5))
MINMAX["toggles"] = (1.0, 1.0, 1.0, 1.0)   # not part of the free layout yet: fixed at the default size


def variant(sc):
    return "single_file" if sc.get("single_file") else "together" if (sc.get("together") or ("pill" in sc and not sc.get("pill"))) else ""


def build_scene(sid, sc):
    """The scene html, laid out in its requested width and height (scenes[].width / .height, scenes[].offset = top-left shift). Returns (html, info)."""
    off = sc.get("offset") or {}
    ox, oy = off.get("x", 0), off.get("y", 0)
    t = sc["type"]
    if "width" not in sc and "height" not in sc:
        XF[sid] = (ox, oy, min(sc.get("scale_x", sc.get("scale", 1)), sc.get("scale_y", sc.get("scale", 1))))
        html = TYPES[t](sid, sc)
        r = _caps_rect(sid); w0, h0 = r[2] - r[0], r[3] - r[1]
        return html, dict(free=False, default=[r[0], r[1], w0, h0], requested=None, clamped=None)
    XF[sid] = (0, 0, 1)
    LY.update(on=True, x0=0, y0=0, X0=0, Y0=0, kx=1.0, ky=1.0, fs=1.0)
    CAPS[sid] = []
    TYPES[t](sid, sc)                       # pass 1: the default layout, to learn the default rectangle
    r0 = _caps_rect(sid); w0, h0 = r0[2] - r0[0], r0[3] - r0[1]
    CAPS[sid] = []
    mnx, mny, mxx, mxy = MINMAX[t]
    if LOOK not in FREE_LOOKS:
        mnx = mny = mxx = mxy = 1.0
    lim = [math.ceil(mnx * w0), math.ceil(mny * h0), min(1080, math.floor(mxx * w0)), min(1920, math.floor(mxy * h0))]
    req_w, req_h = sc.get("width", w0), sc.get("height", h0)
    w = min(max(req_w, lim[0]), max(lim[0], lim[2])); h = min(max(req_h, lim[1]), max(lim[1], lim[3]))
    kx, ky = w / w0, h / h0
    LY.update(on=True, x0=r0[0], y0=r0[1], X0=r0[0] + ox, Y0=r0[1] + oy, kx=kx, ky=ky, fs=min(1.0, kx, ky))
    html = TYPES[t](sid, sc)
    LY.update(on=False, x0=0, y0=0, X0=0, Y0=0, kx=1.0, ky=1.0, fs=1.0)
    return html, dict(free=True, default=[r0[0], r0[1], w0, h0], requested=[r0[0] + ox, r0[1] + oy, req_w, req_h], clamped=(abs(w - req_w) > 0.5 or abs(h - req_h) > 0.5),
                      limits=dict(min_w=lim[0], min_h=lim[1], max_w=lim[2], max_h=lim[3]), kx=kx, ky=ky, fs=min(1.0, kx, ky))


PACK_SKIP = {}
for sc in SC:
    sid = sc["id"]
    try:
        html, info = build_scene(sid, sc)
    except SystemExit as ex:           # a scene variant that this look does not have (preview pack runs every look)
        if not os.environ.get("ADV_PACK"):
            raise
        PACK_SKIP[sid] = str(ex); CAPS.pop(sid, None); LY.update(on=False, sym=False, x0=0, y0=0, X0=0, Y0=0, kx=1.0, ky=1.0, fs=1.0)
        continue
    (V3 / "compositions" / f"{sid}.html").write_text(html)
    r = _caps_rect(sid)
    if r:
        dx, dy, sc_ = XF[sid]
        d = info["default"]; w0, h0 = d[2], d[3]
        mn = MINMAX[sc["type"]] if LOOK in FREE_LOOKS else (1.0, 1.0, 1.0, 1.0)
        if info["free"]:
            fin = [r[0], r[1], r[2] - r[0], r[3] - r[1]]
            RECTS[sid] = dict(type=sc["type"], default=d, requested=info["requested"], clamped=info["clamped"], final=fin, offset=dict(x=sc.get("offset", {}).get("x", 0), y=sc.get("offset", {}).get("y", 0)),
                              scale=1, scale_x=1, scale_y=1, fitted=False, free=True, limits=info["limits"], font_scale=round(info["fs"], 3),
                              hides_avatar=bool(sc.get("hides_avatar", HIDES_AVATAR[sc["type"]])))
        else:
            sx, sy = sc.get("scale_x", sc.get("scale", 1)), sc.get("scale_y", sc.get("scale", 1))
            assert sx > 0 and sy > 0, f"scene {sid}: scale, scale_x and scale_y must be positive"
            RECTS[sid] = dict(type=sc["type"], default=d, requested=[d[0] + dx, d[1] + dy, w0 * sx, h0 * sy], clamped=False, fitted=(sx != sy),
                              final=[d[0] + dx, d[1] + dy, w0 * sc_, h0 * sc_], offset=dict(x=dx, y=dy), scale=sc_, scale_x=sx, scale_y=sy, free=False,
                              limits=dict(min_w=math.ceil(mn[0] * w0), min_h=math.ceil(mn[1] * h0), max_w=min(1080, math.floor(mn[2] * w0)), max_h=min(1920, math.floor(mn[3] * h0))),
                              hides_avatar=bool(sc.get("hides_avatar", HIDES_AVATAR[sc["type"]])))
            CAPS[sid] = [dict(c, left=r[0] + dx + (c["left"] - r[0]) * sc_, top=r[1] + dy + (c["top"] - r[1]) * sc_, w=c["w"] * sc_, h=c["h"] * sc_) for c in CAPS[sid]]
    hosts.append(f'    <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{S[sid][0]}" '
                 f'data-duration="{dur_of(sid)}" data-track-index="1" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>')
PAL = INS.palette(C)
for x in IN:
    sid = x["id"]; CAPS.setdefault(sid, [])
    body, js, css, sf = INS.BUILD[x["type"]](x, PAL, dur_of(sid))
    body, js = INS.skin(body, js, LOOK)
    for r_, kind, label in sf:
        sfx(sid, round(min(max(r_, 0.0), dur_of(sid) - 0.3), 2), kind, label)
    (V3 / "compositions" / f"{sid}.html").write_text(scene(sid, dur_of(sid), body, js, INS.BASE_CSS + css))
    if x["type"] == "photo-promo":
        (V3 / "assets" / "images").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(C["paths"]["assets"] / "images" / x["image"], V3 / "assets" / "images" / x["image"])
    hosts.append(f'    <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{S[sid][0]}" '
                 f'data-duration="{dur_of(sid)}" data-track-index="3" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>')
(V3 / "compositions" / "cap.html").write_text(captions(TOTAL))
hosts.append(f'    <div id="cap" data-composition-id="cap" data-composition-src="compositions/cap.html" data-start="0" data-duration="{TOTAL}" '
             f'data-track-index="2" data-track-kind="captions" data-width="{W}" data-height="{H}"></div>')

INS_CSS = "".join(f"      #{x['id']} {{{{ z-index: 5; }}}}\n" for x in IN)
index = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: #0B1020; }}
      #avatar {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; object-fit: cover; z-index: 0; }}
      #cap {{ z-index: 10; }}
{INS_CSS}    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="{W}" data-height="{H}">
      <video id="avatar" class="clip" src="assets/base.mp4" data-start="0" data-duration="{TOTAL}" data-track-index="0" muted playsinline></video>
{chr(10).join(hosts)}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""
(V3 / "index.html").write_text(index)


def url_guard():
    """Fail the build when any on-screen text (scene text, caption words) holds a link: http, www. or a bare domain ending. `on_screen_allow` (project.json) lists exact strings that may appear."""
    import html as _html
    tld = r"(?:com|net|org|io|ai|app|co|dev|me|ly|tv|xyz|info|biz|us|uk|ca|de|fr|so|to|gg|sh|cc|link|page|site|store|shop|online)"
    rx = re.compile(rf"https?://|www\.|\b[a-z0-9][a-z0-9-]*\.{tld}\b", re.I)
    allow = C.get("on_screen_allow", [])
    bad = []
    for f in sorted((V3 / "compositions").glob("*.html")):
        t = re.sub(r"<(style|script)\b.*?</\1>", " ", f.read_text(), flags=re.S | re.I)
        t = _html.unescape(re.sub(r"<[^>]+>", " ", t))
        for m in rx.finditer(t):
            ctx = t[max(0, m.start() - 20):m.end() + 20].strip()
            if not any(a and a in ctx for a in allow):
                bad.append(f"{f.stem}: {m.group(0)!r} in {ctx!r}")
    if bad:
        raise SystemExit("url guard: on-screen text holds a link (remove it, or list it in project.json on_screen_allow):\n  " + "\n  ".join(bad))


url_guard()
if os.environ.get("ADV_PACK"):
    # preview pack (scripts/adv/preview.py): the same scene functions, run on symbolic lengths with the text replaced by {{tokens}}
    RAW_KEEP = {"id", "type", "icon", "start", "end", "triggers", "trigger", "mode", "beats", "together", "single_file", "pill_flag"}
    LOGO_NAMES = {}

    def _tok(v, path, key=""):
        if key in RAW_KEEP:
            return v
        if isinstance(v, dict):
            return {k: _tok(x, f"{path}.{k}" if path else k, k) for k, x in v.items()}
        if isinstance(v, list):
            return [_tok(x, f"{path}.{i}") for i, x in enumerate(v)]
        if isinstance(v, str) or (key == "step" and isinstance(v, int)):
            return "{{" + path + "}}"
        return v

    def _flat(v, path, key="", out=None):
        out = {} if out is None else out
        if key in RAW_KEEP:
            return out
        if isinstance(v, dict):
            for k, x in v.items():
                _flat(x, f"{path}.{k}" if path else k, k, out)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                _flat(x, f"{path}.{i}", "", out)
        elif isinstance(v, str) or (key == "step" and isinstance(v, int)):
            out[path] = str(v)
        return out

    def _pack_logo_file(n):
        return n
    _real_logo_file = logo_file
    PACK = {}
    _sfx_keep = len(SFX)
    for sc in SC:
        sid = sc["id"]
        if sid in PACK_SKIP:
            PACK[sid] = dict(type=sc["type"], variant=variant(sc), look=LOOK, skipped=PACK_SKIP[sid]); continue
        d = RECTS[sid]["default"]
        tsc = _tok(sc, "")
        logo_file = _pack_logo_file
        _xf, _caps = XF.pop(sid, None), CAPS.get(sid)
        CAPS[sid] = []
        LY.update(on=True, sym=True, x0=d[0], y0=d[1], X0=E("var(--X)"), Y0=E("var(--Y)"), kx=E("var(--W)") / d[2], ky=E("var(--H)") / d[3])
        LY["fs"] = _min(1.0, LY["kx"], LY["ky"])
        html = TYPES[sc["type"]](sid, tsc)
        LY.update(on=False, sym=False, x0=0, y0=0, X0=0, Y0=0, kx=1.0, ky=1.0, fs=1.0)
        logo_file = _real_logo_file
        CAPS[sid] = _caps
        if _xf:
            XF[sid] = _xf
        texts = _flat(sc, "")
        for pth, val in list(texts.items()):
            if pth.endswith(".logo"):
                texts[pth] = _real_logo_file(val)
        css = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
        body = re.search(r'<div id="root"[^>]*>(.*?)\n  </div>\n  <script>', html, re.S).group(1)
        PACK[sid] = dict(type=sc["type"], variant=variant(sc), look=LOOK, default=d, limits=RECTS[sid]["limits"], css=pack_css(css), body=pack_css(body), texts=texts, free=RECTS[sid]["free"] or sc["type"] != "toggles")
    del SFX[_sfx_keep:]
    (TIM := C["paths"]["timing"]).mkdir(parents=True, exist_ok=True)
    (TIM / "pack-raw.json").write_text(json.dumps(PACK))
TIM = C["paths"]["timing"]
TIM.mkdir(parents=True, exist_ok=True)
(TIM / "sfx.json").write_text(json.dumps(dict(total=TOTAL, events=[dict(t=t, kind=k, note=n, label=lb) for t, k, n, lb in SFX],
                                                 windows=S, beats=B, caps={k: v for k, v in CAPS.items()}, rects=RECTS, caption_groups=CAP_GROUPS), indent=1) + "\n")
print("built", V3, {k: (round(v[0], 2), round(v[1], 2)) for k, v in S.items()}, "sfx", len(SFX))
