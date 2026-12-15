#!/usr/bin/env python3
"""Build the HyperFrames project for ai-ad-portfolio v3: "Dynamic Island" capsule graphics over the avatar video.

    python3 scripts/build_v3_project.py     # writes output/ai-ad-portfolio/v3/{index.html,compositions/*} + timing/sfx-v3.json

Timing is the v2 timing (timing-v2.json: Groq word times); the avatar base video is the v2 base (assets/base-v3.mp4 is a copy).
Every capsule lives inside the safe box x 64-888, y 300-960. Captions are a fixed pill at y 1000-1060.
"""
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V3 = ROOT / "output" / "ai-ad-portfolio" / "v3"
TM = json.loads((ROOT / "output" / "ai-ad-portfolio" / "timing" / "timing-v2.json").read_text())
W, H = 1080, 1920
TOTAL = round(TM["total"], 3)
LINES = {it["line"]: it for it in TM["lines"]}
BOX = dict(x0=64, x1=888, y0=300, y1=960)
CAP_TOP, CAP_H = 1000, 60
AMBER = "#FFB84D"

(V3 / "compositions").mkdir(parents=True, exist_ok=True)
(V3 / "assets" / "logos").mkdir(parents=True, exist_ok=True)
for n in ("claude", "ffmpeg", "hyperframes", "groq"):  # supplied files, byte-for-byte
    shutil.copyfile(ROOT / "assets" / "portfolio" / "logos" / f"{n}.png", V3 / "assets" / "logos" / f"{n}.png")
shutil.copyfile(ROOT / "output" / "cards" / "hyperframes.json", V3 / "hyperframes.json")
_base_src = ROOT / "output" / "ai-ad-portfolio" / "v2" / "assets" / "base-v2.mp4"
if _base_src.exists() and not (V3 / "assets" / "base-v3.mp4").exists():
    shutil.copyfile(_base_src, V3 / "assets" / "base-v3.mp4")


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def wt(ln, key, nth=0):
    return [w for w in LINES[ln]["words"] if key.lower() in norm(w["w"])][nth]["t"]


# ------------------------------------------------------------------ scene windows (absolute seconds), same as v2
S = {}
S["s1"] = (LINES[2]["words"][0]["t"], LINES[3]["words"][0]["t"])
S["s2"] = (LINES[3]["words"][0]["t"], LINES[4]["words"][0]["t"])
S["s3"] = (LINES[4]["words"][0]["t"], LINES[5]["words"][0]["t"])
tool_start = round(wt(6, "claude") - 0.3, 3)
S["s4"] = (LINES[5]["words"][0]["t"], tool_start)
got = round(wt(7, "got"), 3)
S["s5"] = (tool_start, got)
S["s6"] = (got, TOTAL)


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


def capsule(sid, cid, left, top, w, h, inner, r=None, float_=True, style=""):
    r = r if r is not None else min(h // 2, 84)
    CAPS.setdefault(sid, []).append(dict(id=cid, left=left, top=top, w=w, h=h, float=float_))
    return (f'    <div class="fl" id="{cid}-fl" style="left:{left}px;top:{top}px;width:{w}px;height:{h}px">'
            f'<div class="cap" id="{cid}" style="border-radius:{r}px;{style}"><div class="ct" id="{cid}-ct">{inner}</div></div></div>')


def geom_json(sid):
    g = {}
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


def scene(sid, dur, body, js, extra=""):
    return f"""<template>
  <style>
{COMMON_CSS}
{extra}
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


# ------------------------------------------------------------------ beats (relative to scene start) + sounds
# s1: drag-drop-file
b = dict(file0=rel("s1", wt(2, "product", 0) - 0.95), file_drop=rel("s1", wt(2, "product", 0) + 0.05),
         row_product=rel("s1", wt(2, "product", 0) + 0.15), row_website=rel("s1", wt(2, "website")),
         photo0=rel("s1", wt(2, "product", 1) - 0.85), photo_drop=rel("s1", wt(2, "photo") + 0.05),
         row_image=rel("s1", wt(2, "photo") + 0.15), row_audience=rel("s1", wt(2, "who")))
B["s1"] = b
sfx("s1", 0.0, "pop", "header"); sfx("s1", 0.14, "tick", "dropzone")
sfx("s1", b["file_drop"], "tick", "file drop"); sfx("s1", b["row_product"], "pop", "row Product")
sfx("s1", b["row_website"], "pop", "row Website"); sfx("s1", b["photo_drop"], "tick", "photo drop")
sfx("s1", b["row_image"], "pop", "row Product image"); sfx("s1", b["row_audience"], "ding", "row Audience")

# s2: slash-menu, typed-command, progress ring, stat capsules
c = wt(3, "code", 0)
b = dict(slash=round(max(0.8, rel("s2", c) - 0.2), 2))
b["menu"] = round(b["slash"] + 0.12, 2)
b["pick"] = round(b["menu"] + 0.75, 2)
b["type0"] = round(b["pick"] + 0.22, 2)
b["send"] = round(rel("s2", wt(3, "hooks")) - 0.1, 2)
b["type1"] = round(b["send"] - 0.1, 2)
b["hooks"] = rel("s2", wt(3, "hooks"))
b["scripts"] = rel("s2", wt(3, "scripts"))
b["shots"] = rel("s2", wt(3, "every"))
b["fill_end"] = round(dur_of("s2") - 0.6, 2)
B["s2"] = b
sfx("s2", 0.0, "pop", "header"); sfx("s2", b["slash"], "tick", "slash typed"); sfx("s2", b["menu"], "pop", "slash menu")
sfx("s2", b["pick"], "tick", "menu pick"); sfx("s2", b["send"], "click", "send")
sfx("s2", b["hooks"], "pop", "Many hooks")
for i in (0.12, 0.28, 0.44):
    sfx("s2", b["hooks"] + i, "tick", "hooks flip")
sfx("s2", b["hooks"] + 0.72, "ding", "hooks settle")
sfx("s2", b["scripts"], "pop", "5 scripts")
for i in range(5):
    sfx("s2", b["scripts"] + 0.14 + 0.14 * i, "tick", f"scripts tick {i + 1}")
sfx("s2", b["scripts"] + 0.9, "ding", "scripts settle")
sfx("s2", b["shots"], "pop", "35 shot prompts"); sfx("s2", b["shots"] + 0.12, "tick", "shots count")
sfx("s2", b["shots"] + 0.5, "ding", "shots settle")

# s3: apple toggles
b = dict(t_hook=rel("s3", wt(4, "hook")), t_script=rel("s3", wt(4, "script")), t_clips=rel("s3", wt(4, "clips")),
         t_voice=rel("s3", wt(4, "voiceover")), t_images=rel("s3", wt(4, "visuals")))
b["rows"] = [0.14, 0.26, 0.38, 0.50, 0.62]
B["s3"] = b
sfx("s3", 0.0, "pop", "header")
for i, r_ in enumerate(b["rows"]):
    sfx("s3", r_, "tick", f"toggle row {i + 1}")
for k in ("t_hook", "t_script", "t_clips", "t_voice"):
    sfx("s3", b[k], "tick", f"toggle {k}")
sfx("s3", b["t_images"], "ding", "toggle t_images")

# s4: typed command, progress, finished ad
b = dict(type0=rel("s4", wt(5, "type")))
b["type1"] = round(b["type0"] + 0.75, 2)
b["send"] = round(max(b["type1"] + 0.15, rel("s4", wt(5, "command"))), 2)
b["run0"] = round(b["send"] + 0.15, 2)
b["run1"] = round(b["run0"] + 1.1, 2)
b["banner"] = round(max(b["run1"] + 0.1, rel("s4", wt(5, "claude"))), 2)
b["chips"] = [round(b["banner"] + 0.35 + 0.2 * i, 2) for i in range(4)]
B["s4"] = b
sfx("s4", 0.0, "pop", "header"); sfx("s4", 0.12, "pop", "command bar"); sfx("s4", b["type0"], "tick", "typing starts")
sfx("s4", b["send"], "click", "send"); sfx("s4", b["run0"] - 0.05, "pop", "timeline"); sfx("s4", b["run0"] + 0.1, "pop", "progress")
sfx("s4", b["run1"], "tick", "100%"); sfx("s4", b["banner"], "chime", "Finished ad")
for i, ct in enumerate(b["chips"]):
    sfx("s4", ct, "tick", f"chip {i + 1}")

# s5: toolkit
b = dict(claude=rel("s5", wt(6, "claude")), mcp=rel("s5", wt(6, "mcp")), ffmpeg=rel("s5", wt(6, "ffmpeg")),
         hyperframes=rel("s5", wt(6, "hyperframes") - 0.1), groq=rel("s5", wt(6, "groq") - 0.2))
B["s5"] = b
sfx("s5", 0.0, "pop", "header"); sfx("s5", b["claude"], "pop", "Claude Code tile"); sfx("s5", b["claude"] + 0.14, "tick", "Claude chip")
sfx("s5", b["mcp"], "tick", "MCP pulse")
for k, nm in (("ffmpeg", "FFmpeg"), ("hyperframes", "HyperFrames"), ("groq", "Groq")):
    sfx("s5", b[k], "pop", f"{nm} tile"); sfx("s5", b[k] + 0.14, "tick", f"{nm} chip")

# s6: end card
b = dict(row1=0.55, row2=0.8, row3=1.05, cursor=1.6, tap=2.2, brief=3.2)
B["s6"] = b
sfx("s6", 0.0, "pop", "header"); sfx("s6", b["row1"], "tick", "Portfolio")
sfx("s6", b["row2"], "tick", "Email"); sfx("s6", b["row3"], "tick", "WhatsApp")
sfx("s6", b["tap"], "click", "tap"); sfx("s6", b["brief"], "chime", "closing line")
SFX.sort()


# ------------------------------------------------------------------ scenes
def s1():
    def row(i, label, left, top):
        return capsule("s1", f"s1-r{i}", left, top, 402, 112,
                       f'<div style="display:flex;align-items:center;gap:16px;padding-left:28px"><div class="dot" id="s1-d{i}">{CHECK}</div>'
                       f'<span class="lbl" style="font-size:32px">{label}</span></div>')
    hdr = capsule("s1", "s1-h", 64, 320, 824, 190,
                  f'<div style="display:flex;align-items:center;gap:26px;padding-left:44px">{ico(ICON_UPLOAD, "s1-glow")}'
                  f'<div><span class="sp">Step 1</span><div class="lbl" style="font-size:40px;margin-top:12px;white-space:nowrap">Tell me about your product</div></div></div>')
    dz = capsule("s1", "s1-dz", 64, 530, 824, 160,
                 f'<div id="s1-ring" style="position:absolute;left:16px;top:16px;right:16px;bottom:16px;border-radius:64px;border:3px dashed rgba(255,184,77,0.55)"></div>'
                 f'<div id="s1-hint" class="lbl" style="position:absolute;left:0;right:0;text-align:center;font-size:34px;opacity:.75">Drop here</div>'
                 f'<div id="s1-filedone" style="position:absolute;left:60px;top:48px;height:64px;padding:0 24px;border-radius:32px;background:#1A1D26;display:flex;align-items:center;gap:12px;opacity:0">{FILE}<span class="lbl" style="font-size:30px">brief.pdf</span></div>'
                 f'<div id="s1-photodone" style="position:absolute;left:340px;top:38px;width:84px;height:84px;opacity:0">{PHOTO}</div>')
    rows = (row(1, "Product", 64, 710) + row(2, "Website", 486, 710) + row(3, "Product image", 64, 842) + row(4, "Audience", 486, 842))
    drag = (f'<div id="s1-file" style="position:absolute;left:600px;top:800px;height:64px;padding:0 24px;border-radius:32px;background:#1A1D26;border:1px solid rgba(255,255,255,0.18);'
            f'display:flex;align-items:center;gap:12px;opacity:0">{FILE}<span class="lbl" style="font-size:30px">brief.pdf</span></div>'
            f'<div id="s1-photo" style="position:absolute;left:700px;top:840px;width:84px;height:84px;opacity:0">{PHOTO}</div>'
            f'<div id="s1-cur1" style="position:absolute;left:700px;top:830px;opacity:0">{CURSOR}</div>'
            f'<div id="s1-cur2" style="position:absolute;left:760px;top:880px;opacity:0">{CURSOR}</div>')
    body = "\n".join([hdr, dz, rows, drag])
    js = """      const caps = ["s1-h", "s1-dz", "s1-r1", "s1-r2", "s1-r3", "s1-r4"];
      caps.forEach(hide);
      gsap.set(["#s1-file", "#s1-photo", "#s1-cur1", "#s1-cur2"], { x: 0, y: 0 });
      grow(tl, "s1-h", 0); grow(tl, "s1-dz", 0.14);
      pulse(tl, "#s1-glow", 0.55, 0.45, 1.3);
      // file drag: a chip + cursor travel into the drop zone, the zone brightens, the chip lands
      tl.to(["#s1-file", "#s1-cur1"], { opacity: 1, duration: 0.2 }, B.file0);
      tl.to("#s1-file", { x: -476, y: -222, duration: B.file_drop - B.file0 - 0.25, ease: "power2.inOut" }, B.file0 + 0.2);
      tl.to("#s1-cur1", { x: -452, y: -226, duration: B.file_drop - B.file0 - 0.25, ease: "power2.inOut" }, B.file0 + 0.2);
      tl.to("#s1-ring", { borderColor: "#FFB84D", duration: 0.2 }, B.file_drop - 0.3);
      tl.to("#s1-file", { opacity: 0, scale: 0.85, duration: 0.14 }, B.file_drop);
      tl.to("#s1-hint", { opacity: 0, duration: 0.1 }, B.file_drop);
      tl.to("#s1-cur1", { opacity: 0, duration: 0.2 }, B.file_drop + 0.1);
      gsap.set("#s1-filedone", { scale: 0.7 });
      tl.to("#s1-filedone", { opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.6)" }, B.file_drop);
      grow(tl, "s1-r1", B.row_product); tickOn(tl, "#s1-d1", B.row_product + 0.2);
      grow(tl, "s1-r2", B.row_website); tickOn(tl, "#s1-d2", B.row_website + 0.2);
      // photo drag
      tl.to(["#s1-photo", "#s1-cur2"], { opacity: 1, duration: 0.2 }, B.photo0);
      tl.to("#s1-photo", { x: -316, y: -272, duration: B.photo_drop - B.photo0 - 0.25, ease: "power2.inOut" }, B.photo0 + 0.2);
      tl.to("#s1-cur2", { x: -296, y: -264, duration: B.photo_drop - B.photo0 - 0.25, ease: "power2.inOut" }, B.photo0 + 0.2);
      tl.to("#s1-photo", { opacity: 0, scale: 0.85, duration: 0.14 }, B.photo_drop);
      tl.to("#s1-cur2", { opacity: 0, duration: 0.2 }, B.photo_drop + 0.1);
      gsap.set("#s1-photodone", { scale: 0.7 });
      tl.to("#s1-photodone", { opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.6)" }, B.photo_drop);
      grow(tl, "s1-r3", B.row_image); tickOn(tl, "#s1-d3", B.row_image + 0.2);
      grow(tl, "s1-r4", B.row_audience); tickOn(tl, "#s1-d4", B.row_audience + 0.2);
      drift(tl, caps);
      exitAll(tl, caps);"""
    return scene("s1", dur_of("s1"), body, js)


def s2():
    ring = ('<div style="position:relative;width:128px;height:128px;flex:none">'
            '<div id="s2-glow" style="position:absolute;inset:6px;border-radius:50%;box-shadow:0 0 30px 6px rgba(255,184,77,0.55)"></div>'
            '<svg id="s2-ring" width="128" height="128" viewBox="0 0 128 128" style="position:absolute;left:0;top:0">'
            '<circle cx="64" cy="64" r="58" fill="none" stroke="rgba(255,255,255,0.12)" stroke-width="12"/>'
            f'<circle id="s2-arc" cx="64" cy="64" r="58" fill="none" stroke="{AMBER}" stroke-width="12" stroke-linecap="round" stroke-dasharray="364.4" stroke-dashoffset="364.4" transform="rotate(-90 64 64)"/></svg>'
            f'<div style="position:absolute;left:12px;top:12px;width:104px;height:104px;border-radius:50%;background:#11131A;display:flex;align-items:center;justify-content:center">{ICON_TERMINAL}</div></div>')
    hdr = capsule("s2", "s2-h", 64, 400, 824, 278,
                  f'<div style="position:absolute;left:36px;top:24px">{ring}</div>'
                  '<div style="position:absolute;left:188px;top:30px;right:30px">'
                  '<span class="sp">Step 2</span>'
                  '<div class="lbl" style="font-size:42px;margin-top:10px;line-height:1.1">Claude Code</div>'
                  '<div style="position:relative;height:38px;margin-top:6px;font-size:30px;color:rgba(255,255,255,0.72)">'
                  f'<span id="s2-st1" style="position:absolute;left:0;top:0;white-space:nowrap;color:{AMBER}">Reading brief</span>'
                  '<span id="s2-st2" style="position:absolute;left:0;top:0;white-space:nowrap;opacity:0">Writing hooks</span>'
                  '<span id="s2-st3" style="position:absolute;left:0;top:0;white-space:nowrap;opacity:0">Writing scripts</span></div></div>'
                  '<div style="position:absolute;left:28px;top:172px;width:768px;height:76px;border-radius:38px;background:#12141C;border:1px solid rgba(255,255,255,0.09);display:flex;align-items:center;padding:0 12px 0 28px">'
                  '<div style="flex:1;font-size:26px;font-weight:500;white-space:nowrap;overflow:hidden"><span id="s2-typed"></span><span class="caret" id="s2-caret"></span></div>'
                  f'<div class="send" id="s2-send" style="width:52px;height:52px">{SEND}</div></div>', r=84)
    menu = capsule("s2", "s2-menu", 64, 704, 380, 240,
                   '<div style="padding-left:34px;width:100%;display:flex;flex-direction:column;gap:6px">'
                   '<div id="s2-m1" class="lbl" style="font-size:34px;padding:8px 22px;border-radius:30px;width:300px">/brief</div>'
                   '<div class="lbl" style="font-size:34px;padding:8px 22px;opacity:.6">/hooks</div>'
                   '<div class="lbl" style="font-size:34px;padding:8px 22px;opacity:.6">/shots</div></div>', r=84)

    def stat(i, left, w, num, label):
        return capsule("s2", f"s2-st{i}c", left, 700, w, 248,
                       f'<div style="width:100%;text-align:center"><div id="s2-n{i}" style="font-size:76px;font-weight:300;line-height:1;letter-spacing:-0.02em">{num}</div>'
                       f'<div style="font-size:28px;font-weight:500;margin-top:14px;color:rgba(255,255,255,0.8)">{label}</div></div>', r=88)
    stats = stat(1, 64, 261, "1", "hooks") + stat(2, 345, 262, "1", "scripts") + stat(3, 627, 261, "0", "shot prompts")
    body = "\n".join([hdr, menu, stats])
    js = """      const caps = ["s2-h", "s2-menu", "s2-st1c", "s2-st2c", "s2-st3c"];
      caps.forEach(hide);
      grow(tl, "s2-h", 0);
      pulse(tl, "#s2-glow", 0.45, 0.55, 0.9);
      // ring: spins the whole time and fills 0 -> 72 %
      tl.to("#s2-ring", { rotation: 1440, duration: D, ease: "none", transformOrigin: "50% 50%" }, 0);
      const pr = { p: 0 };
      tl.to(pr, { p: 0.72, duration: B.fill_end - 0.4, ease: "power1.inOut", onUpdate() { SEL("#s2-arc").style.strokeDashoffset = String(364.4 * (1 - pr.p)); } }, 0.4);
      // status line
      tl.to("#s2-st1", { opacity: 0, y: -10, duration: 0.18 }, B.hooks - 0.05);
      gsap.set(["#s2-st2", "#s2-st3"], { y: 10 });
      tl.to("#s2-st2", { opacity: 1, y: 0, duration: 0.22 }, B.hooks);
      tl.to("#s2-st2", { opacity: 0, y: -10, duration: 0.18 }, B.scripts - 0.05);
      tl.to("#s2-st3", { opacity: 1, y: 0, duration: 0.22 }, B.scripts);
      // slash menu, then the typed command with a blinking cursor
      blink(tl, "#s2-caret", B.slash, B.send + 0.1);
      typeText(tl, SEL("#s2-typed"), "/", B.slash, B.slash + 0.08);
      grow(tl, "s2-menu", B.menu);
      tl.to("#s2-m1", { backgroundColor: "rgba(255,184,77,0.9)", color: "#05060A", duration: 0.15 }, B.pick - 0.2);
      shrink(tl, "s2-menu", B.pick, 0.3);
      typeText(tl, SEL("#s2-typed"), "Turn this into hooks, scripts and shot prompts.", B.type0, B.type1);
      sendTap(tl, "#s2-send", B.send);
      // stat capsules pop on the spoken words
      grow(tl, "s2-st1c", B.hooks);
      const fl = { n: 0 };
      tl.to(fl, { n: 8, duration: 0.64, ease: "none", onUpdate() { const k = Math.floor(fl.n); SEL("#s2-n1").textContent = k >= 7 ? "Many" : String(k + 1); } }, B.hooks + 0.1);
      bounce(tl, "#s2-n1", B.hooks + 0.74);
      grow(tl, "s2-st2c", B.scripts);
      const sc = { n: 0 };
      tl.to(sc, { n: 5, duration: 0.7, ease: "none", onUpdate() { SEL("#s2-n2").textContent = String(Math.max(1, Math.ceil(sc.n - 0.001))); } }, B.scripts + 0.12);
      for (let i = 0; i < 5; i++) bounce(tl, "#s2-n2", B.scripts + 0.14 + 0.14 * i);
      grow(tl, "s2-st3c", B.shots);
      const sh = { n: 0 };
      tl.to(sh, { n: 35, duration: 0.45, ease: "power2.out", onUpdate() { SEL("#s2-n3").textContent = String(Math.round(sh.n)); } }, B.shots + 0.1);
      bounce(tl, "#s2-n3", B.shots + 0.55);
      drift(tl, caps);
      exitAll(tl, ["s2-h", "s2-st1c", "s2-st2c", "s2-st3c"], 0.3, 0.26);"""
    return scene("s2", dur_of("s2"), body, js)


def s3():
    labels = ["Strongest hook", "Strongest script", "Video clips", "Voiceover", "Images"]
    hdr = capsule("s3", "s3-h", 64, 300, 824, 140,
                  f'<div style="display:flex;align-items:center;gap:26px;padding-left:34px">{ico(ICON_SLIDERS, "s3-glow")}'
                  '<div><span class="sp">Step 3</span><div class="lbl" style="font-size:40px;margin-top:10px;white-space:nowrap">Generate your assets</div></div></div>', r=70)
    rows = ""
    for i, lab in enumerate(labels):
        rows += capsule("s3", f"s3-r{i + 1}", 64, 452 + i * 100, 824, 92,
                        f'<div style="display:flex;align-items:center;justify-content:space-between;width:100%;padding:0 22px 0 40px">'
                        f'<span class="lbl" style="font-size:34px">{lab}</span>'
                        f'<div id="s3-tr{i + 1}" style="width:112px;height:62px;border-radius:31px;background:#2A2D38;position:relative;flex:none">'
                        f'<div id="s3-kn{i + 1}" style="position:absolute;left:4px;top:4px;width:54px;height:54px;border-radius:50%;background:#fff;box-shadow:0 3px 8px rgba(0,0,0,.45)"></div></div></div>')
    body = hdr + "\n" + rows
    js = """      const caps = ["s3-h", "s3-r1", "s3-r2", "s3-r3", "s3-r4", "s3-r5"];
      caps.forEach(hide);
      grow(tl, "s3-h", 0);
      B.rows.forEach((t, i) => grow(tl, "s3-r" + (i + 1), t));
      pulse(tl, "#s3-glow", 0.55, 0.45, 1.3);
      [B.t_hook, B.t_script, B.t_clips, B.t_voice, B.t_images].forEach((t, i) => {
        const n = i + 1;
        tl.to("#s3-kn" + n, { x: 50, duration: 0.32, ease: "back.out(1.4)" }, t);
        tl.to("#s3-tr" + n, { backgroundColor: "#34C759", duration: 0.3 }, t);
      });
      drift(tl, caps);
      exitAll(tl, caps);"""
    return scene("s3", dur_of("s3"), body, js)


def s4():
    hdr = capsule("s4", "s4-h", 64, 320, 824, 150,
                  f'<div style="display:flex;align-items:center;gap:26px;padding-left:34px">{ico(ICON_BOLT, "s4-glow")}'
                  '<div><span class="sp">Step 4</span><div class="lbl" style="font-size:38px;margin-top:10px;white-space:nowrap">Paste and type one command</div></div></div>', r=75)
    cmd = capsule("s4", "s4-c", 64, 490, 824, 100,
                  '<div style="display:flex;align-items:center;width:100%;padding:0 22px 0 44px">'
                  '<div style="flex:1;font-size:42px;font-weight:600"><span id="s4-typed"></span><span class="caret" id="s4-caret"></span></div>'
                  f'<div class="send" id="s4-send" style="width:64px;height:64px">{SEND}</div></div>')
    bars = ('<div style="position:relative;width:100%;height:100%;padding:0 54px">'
            '<div id="s4-b1" style="position:absolute;left:54px;top:36px;height:34px;width:300px;border-radius:17px;background:rgba(255,255,255,.34)"></div>'
            '<div id="s4-b2" style="position:absolute;left:366px;top:36px;height:34px;width:190px;border-radius:17px;background:rgba(255,255,255,.22)"></div>'
            f'<div id="s4-b3" style="position:absolute;left:54px;top:78px;height:34px;width:560px;border-radius:17px;background:{AMBER};opacity:.8"></div>'
            '<div id="s4-b4" style="position:absolute;left:120px;top:120px;height:34px;width:420px;border-radius:17px;background:rgba(255,255,255,.18)"></div>'
            '<div id="s4-head" style="position:absolute;left:54px;top:22px;width:5px;height:146px;border-radius:3px;background:#FFFFFF"></div></div>')
    tlc = capsule("s4", "s4-tl", 64, 610, 824, 190, bars, r=80)
    prog = capsule("s4", "s4-p", 64, 820, 824, 120,
                   '<div style="display:flex;align-items:center;gap:22px;width:100%;padding:0 40px 0 52px">'
                   '<div style="flex:1;height:26px;border-radius:13px;background:rgba(255,255,255,.14);overflow:hidden">'
                   f'<div id="s4-fill" style="width:100%;height:100%;background:{AMBER};border-radius:13px;transform-origin:0 50%"></div></div>'
                   '<div id="s4-pct" style="width:120px;text-align:right;font-weight:600;font-size:44px">0%</div></div>')
    banner = capsule("s4", "s4-bn", 64, 610, 824, 130,
                     f'<div style="display:flex;align-items:center;gap:26px;padding-left:22px"><div style="width:90px;height:90px;border-radius:50%;background:#05060A;display:flex;align-items:center;justify-content:center">{ICON_PLAY}</div>'
                     '<div style="font-weight:700;font-size:58px;color:#05060A;letter-spacing:-0.02em">Finished ad</div></div>', style=f"background:{AMBER};border-color:rgba(5,6,10,0.25)")
    chips = ""
    for i, (lab, l, t) in enumerate([("Captions", 64, 760), ("Cuts", 486, 760), ("Sound", 64, 860), ("Real product", 486, 860)]):
        chips += capsule("s4", f"s4-k{i + 1}", l, t, 402, 84, f'<div style="width:100%;text-align:center;font-size:34px;font-weight:600">{lab}</div>')
    body = "\n".join([hdr, cmd, tlc, prog, banner, chips])
    js = """      const caps = ["s4-h", "s4-c", "s4-tl", "s4-p", "s4-bn", "s4-k1", "s4-k2", "s4-k3", "s4-k4"];
      caps.forEach(hide);
      gsap.set("#s4-fill", { scaleX: 0 });
      grow(tl, "s4-h", 0); grow(tl, "s4-c", 0.12);
      pulse(tl, "#s4-glow", 0.55, 0.45, 1.3);
      blink(tl, "#s4-caret", B.type0, B.send + 0.1);
      typeText(tl, SEL("#s4-typed"), "assemble", B.type0, B.type1);
      sendTap(tl, "#s4-send", B.send);
      // timeline + render bar: the playhead runs, the bar fills to 100 %
      grow(tl, "s4-tl", B.run0 - 0.05); grow(tl, "s4-p", B.run0 + 0.08);
      const run = B.run1 - B.run0;
      tl.fromTo("#s4-head", { x: 0 }, { x: 640, duration: run, ease: "none" }, B.run0 + 0.2);
      tl.to("#s4-fill", { scaleX: 1, duration: run, ease: "none" }, B.run0 + 0.2);
      const pc = { n: 0 };
      tl.to(pc, { n: 100, duration: run, ease: "none", onUpdate() { SEL("#s4-pct").textContent = Math.round(pc.n) + "%"; } }, B.run0 + 0.2);
      shrink(tl, "s4-tl", B.banner - 0.12, 0.26); shrink(tl, "s4-p", B.banner - 0.12, 0.26);
      grow(tl, "s4-bn", B.banner);
      B.chips.forEach((t, i) => grow(tl, "s4-k" + (i + 1), t));
      drift(tl, caps);
      exitAll(tl, ["s4-h", "s4-c", "s4-bn", "s4-k1", "s4-k2", "s4-k3", "s4-k4"]);"""
    return scene("s4", dur_of("s4"), body, js)


def s5():
    hdr = capsule("s5", "s5-h", 64, 300, 824, 168,
                  '<div style="display:flex;align-items:center;justify-content:space-between;width:100%;padding:0 44px">'
                  '<div class="lbl" style="font-size:38px;line-height:1.2">Claude Code + MCP<br>+ AI automation</div>'
                  f'<div id="s5-mcp" style="background:{AMBER};color:#05060A;font-weight:700;font-size:34px;line-height:1;padding:12px 30px 14px;border-radius:999px">MCP</div></div>')

    def tool(i, logo, name, job, left, top):
        return capsule("s5", f"s5-t{i}", left, top, 402, 224,
                       f'<div style="display:flex;align-items:center;gap:18px;padding-left:26px;width:100%">'
                       f'<div class="lg" id="s5-lg{i}"><img src="assets/logos/{logo}.png" alt="{name} logo"/></div>'
                       f'<div style="width:232px"><div class="lbl" style="font-size:34px;white-space:nowrap">{name}</div>'
                       f'<div style="font-size:26px;line-height:1.2;margin-top:6px;color:rgba(255,255,255,0.78)">{job}</div></div></div>', r=84)
    tools = (tool(1, "claude", "Claude Code", "writes the scripts", 64, 492) + tool(2, "ffmpeg", "FFmpeg", "cuts and joins clips", 486, 492)
             + tool(3, "hyperframes", "HyperFrames", "captions and motion graphics", 64, 736) + tool(4, "groq", "Groq", "times captions to the voice", 486, 736))
    body = hdr + "\n" + tools
    js = """      const caps = ["s5-h", "s5-t1", "s5-t2", "s5-t3", "s5-t4"];
      caps.forEach(hide);
      gsap.set(["#s5-lg1", "#s5-lg2", "#s5-lg3", "#s5-lg4"], { scale: 0 });   // only the chip around each logo moves
      grow(tl, "s5-h", 0);
      [["s5-t1", "#s5-lg1", B.claude], ["s5-t2", "#s5-lg2", B.ffmpeg], ["s5-t3", "#s5-lg3", B.hyperframes], ["s5-t4", "#s5-lg4", B.groq]].forEach(([id, lg, t]) => {
        grow(tl, id, t);
        tl.to(lg, { scale: 1, duration: 0.4, ease: "back.out(2.2)" }, t + 0.14);
      });
      // the MCP pill pulses once, on the spoken word
      tl.to("#s5-mcp", { scale: 1.22, duration: 0.16, ease: "power2.out" }, B.mcp);
      tl.to("#s5-mcp", { scale: 1, duration: 0.32, ease: "back.out(2)" }, B.mcp + 0.16);
      drift(tl, caps);
      exitAll(tl, caps);"""
    return scene("s5", dur_of("s5"), body, js)


def s6():
    hdr = capsule("s6", "s6-h", 64, 310, 824, 130,
                  f'<div class="lbl" style="font-size:58px;width:100%;text-align:center;letter-spacing:-0.02em">Want ads like <span style="color:{AMBER}">this</span>?</div>')

    def row(i, label, icon, top):
        return capsule("s6", f"s6-r{i}", 64, top, 824, 116,
                       f'<div style="display:flex;align-items:center;gap:26px;width:100%;padding:0 40px 0 6px">{ico(icon)}'
                       f'<span class="lbl" style="font-size:42px;flex:1">{label}</span>'
                       f'<svg width="24" height="38" viewBox="0 0 22 34" fill="none"><path d="M4 4l14 13L4 30" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg></div>')
    rows = row(1, "Check my portfolio", ICON_GRID, 460) + row(2, "Email", ICON_MAIL, 592) + row(3, "WhatsApp", ICON_CHAT, 724)
    nb = capsule("s6", "s6-nb", 64, 856, 824, 104,
                 '<div style="width:100%;padding:0 44px;font-size:30px;font-weight:500;line-height:1.25;text-align:center;text-wrap:balance">'
                 'No brief yet? Tell me what you sell, I\'ll bring the ideas.</div>')
    extra = (f'<div id="s6-flash" style="position:absolute;left:64px;top:460px;width:824px;height:116px;border-radius:58px;background:{AMBER};opacity:0"></div>'
             f'<div id="s6-cur" style="position:absolute;left:0;top:0;opacity:0">{CURSOR}</div>'
             f'<div id="s6-rip" style="position:absolute;left:668px;top:488px;width:60px;height:60px;border-radius:50%;border:4px solid {AMBER};opacity:0"></div>')
    body = "\n".join([hdr, rows, nb, extra])
    js = """      const caps = ["s6-h", "s6-r1", "s6-r2", "s6-r3", "s6-nb"];
      hide("s6-h"); hide("s6-nb");
      grow(tl, "s6-h", 0);
      rise(tl, "s6-r1", B.row1); rise(tl, "s6-r2", B.row2); rise(tl, "s6-r3", B.row3);
      grow(tl, "s6-nb", B.brief);
      // one light tap on "Check my portfolio"
      gsap.set("#s6-cur", { x: 800, y: 640 });
      tl.to("#s6-cur", { opacity: 1, x: 690, y: 520, duration: 0.55, ease: "power2.inOut" }, B.cursor);
      tl.to("#s6-cur", { scale: 0.88, duration: 0.09 }, B.tap - 0.05);
      tl.to("#s6-cur", { scale: 1, duration: 0.2, ease: "back.out(2)" }, B.tap + 0.04);
      gsap.set("#s6-rip", { scale: 0.4 });
      tl.to("#s6-rip", { opacity: 0.9, duration: 0.03 }, B.tap);
      tl.to("#s6-rip", { scale: 1.8, duration: 0.5, ease: "power2.out" }, B.tap);
      tl.to("#s6-rip", { opacity: 0, duration: 0.35 }, B.tap + 0.15);
      tl.to("#s6-flash", { opacity: 0.4, duration: 0.08 }, B.tap);
      tl.to("#s6-flash", { opacity: 0, duration: 0.45 }, B.tap + 0.1);
      tl.to("#s6-r1", { scale: 0.97, duration: 0.09 }, B.tap);
      tl.to("#s6-r1", { scale: 1, duration: 0.3, ease: "power2.out" }, B.tap + 0.09);
      tl.to("#s6-cur", { opacity: 0, duration: 0.4 }, B.tap + 0.7);
      drift(tl, caps);"""
    return scene("s6", dur_of("s6"), body, js)


def captions(total):
    groups = []
    for ln in range(1, 8):
        ws = LINES[ln]["words"]
        cur, gs = [], []
        for w in ws:
            cur.append(w)
            if len(cur) >= 3 or re.search(r"[.?!,]$", w["w"]):
                gs.append(cur); cur = []
        if cur:
            gs.append(cur)
        if len(gs) > 1 and len(gs[-1]) == 1 and len(gs[-2]) < 3:
            gs[-2] += gs.pop()
        line_end = LINES[ln]["offset"] + LINES[ln]["length"] - 0.10 + 0.05
        for gi, g in enumerate(gs):
            gend = gs[gi + 1][0]["t"] if gi + 1 < len(gs) else line_end
            groups.append(dict(start=g[0]["t"], end=round(gend, 3), words=g))
    extra = f"""
.cg {{ position: absolute; left: 64px; width: 824px; top: {CAP_TOP}px; height: {CAP_H}px; text-align: center; }}
.cp {{ display: inline-block; height: {CAP_H}px; background: #101114; color: #FFFFFF; border-radius: 30px; padding: 0 30px;
  font-weight: 900; font-size: 42px; line-height: {CAP_H}px; letter-spacing: -0.01em; white-space: nowrap; }}
"""
    html, js = [], []
    for gi, g in enumerate(groups):
        ws = "".join(f'<span class="w" id="cap-{gi}-{wi}">{w["w"]}</span> ' for wi, w in enumerate(g["words"])).rstrip()
        html.append(f'    <div class="cg" id="cap-g{gi}"><span class="cp">{ws}</span></div>')
        js.append(f'      gsap.set("#cap-g{gi}", {{ autoAlpha: 0 }});')
        js.append(f'      tl.set("#cap-g{gi}", {{ autoAlpha: 1 }}, {g["start"]});')
        js.append(f'      tl.set("#cap-g{gi}", {{ autoAlpha: 0 }}, {max(g["start"] + 0.1, g["end"])});')
        for wi, w in enumerate(g["words"]):
            t_on = w["t"]
            t_off = g["words"][wi + 1]["t"] if wi + 1 < len(g["words"]) else g["end"]
            js.append(f'      tl.fromTo("#cap-{gi}-{wi}", {{ color: "#FFFFFF" }}, {{ color: "#FFD27A", duration: 0.05 }}, {t_on});')
            js.append(f'      tl.to("#cap-{gi}-{wi}", {{ color: "#FFFFFF", duration: 0.05 }}, {max(t_on + 0.1, t_off - 0.02)});')
    CAPS["cap"] = []
    return scene("cap", total, "\n".join(html), "\n".join(js), extra)


BUILD = {"s1": s1, "s2": s2, "s3": s3, "s4": s4, "s5": s5, "s6": s6}
hosts = []
for sid, fn in BUILD.items():
    (V3 / "compositions" / f"{sid}.html").write_text(fn())
    hosts.append(f'    <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{S[sid][0]}" '
                 f'data-duration="{dur_of(sid)}" data-track-index="1" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>')
(V3 / "compositions" / "cap.html").write_text(captions(TOTAL))
hosts.append(f'    <div id="cap" data-composition-id="cap" data-composition-src="compositions/cap.html" data-start="0" data-duration="{TOTAL}" '
             f'data-track-index="2" data-track-kind="captions" data-width="{W}" data-height="{H}"></div>')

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
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="{W}" data-height="{H}">
      <video id="avatar" class="clip" src="assets/base-v3.mp4" data-start="0" data-duration="{TOTAL}" data-track-index="0" muted playsinline></video>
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
TIM = ROOT / "output" / "ai-ad-portfolio" / "timing"
(TIM / "sfx-v3.json").write_text(json.dumps(dict(total=TOTAL, events=[dict(t=t, kind=k, note=n, label=lb) for t, k, n, lb in SFX],
                                                 windows=S, beats=B, caps={k: v for k, v in CAPS.items()}), indent=1) + "\n")
print("built", V3, {k: (round(v[0], 2), round(v[1], 2)) for k, v in S.items()}, "sfx", len(SFX))
