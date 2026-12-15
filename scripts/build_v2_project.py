#!/usr/bin/env python3
"""Build the HyperFrames project for ai-ad-portfolio v2 (iPhone-style glass graphics over the avatar video).

    python3 scripts/assemble_portfolio_v2.py analyze && python3 scripts/assemble_portfolio_v2.py base
    python3 scripts/build_v2_project.py        # writes output/ai-ad-portfolio/v2/{index.html,compositions/*}  + sfx list

Panels are built in the SAME composition as the video (a muted <video>), so backdrop-filter blurs the real wall.
Effects follow docs/effects-library.md (one effect at a time, triggered on the spoken word).
"""
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V2 = ROOT / "output" / "ai-ad-portfolio" / "v2"
TM = json.loads((ROOT / "output" / "ai-ad-portfolio" / "timing" / "timing-v2.json").read_text())
W, H, FPS = 1080, 1920, 30
TOTAL = round(TM["total"], 3)
ENTER, EXIT = 0.5, 0.3
LINES = {it["line"]: it for it in TM["lines"]}
CAPTION_Y = 1030

(V2 / "compositions").mkdir(parents=True, exist_ok=True)
(V2 / "assets" / "logos").mkdir(parents=True, exist_ok=True)
for n in ("claude", "ffmpeg", "hyperframes", "groq"):  # supplied files, byte-for-byte
    shutil.copyfile(ROOT / "assets" / "portfolio" / "logos" / f"{n}.png", V2 / "assets" / "logos" / f"{n}.png")
shutil.copyfile(ROOT / "output" / "cards" / "hyperframes.json", V2 / "hyperframes.json")


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def wt(ln, key, nth=0):
    hits = [w for w in LINES[ln]["words"] if key.lower() in norm(w["w"])]
    return hits[nth]["t"]


# ------------------------------------------------------------------ scene windows (absolute seconds)
S = {}
S["s1"] = (LINES[2]["words"][0]["t"], LINES[3]["words"][0]["t"])
S["s2"] = (LINES[3]["words"][0]["t"], LINES[4]["words"][0]["t"])
S["s3"] = (LINES[4]["words"][0]["t"], LINES[5]["words"][0]["t"])
tool_start = round(wt(6, "claude") - 0.3, 3)
S["s4"] = (LINES[5]["words"][0]["t"], tool_start)
got = wt(7, "got")
S["s5"] = (tool_start, round(got, 3))
S["s6"] = (round(got, 3), TOTAL)


def rel(sid, t):
    return round(max(0.0, t - S[sid][0]), 2)


B = {}
SFX = []  # (absolute time, kind, note)

# s1: drag-drop-file
t = S["s1"][0]
B["s1"] = dict(
    file0=rel("s1", wt(2, "product", 0) - 0.9), file_drop=rel("s1", wt(2, "product", 0) + 0.05),
    row_product=rel("s1", wt(2, "product", 0) + 0.15), row_website=rel("s1", wt(2, "website")),
    photo0=rel("s1", wt(2, "product", 1) - 0.8), photo_drop=rel("s1", wt(2, "photo") + 0.05),
    row_image=rel("s1", wt(2, "photo") + 0.15), row_audience=rel("s1", wt(2, "who")))
SFX += [(S["s1"][0], "pop", "E6"), (S["s1"][0] + B["s1"]["file_drop"], "tick", "B5"),
        (S["s1"][0] + B["s1"]["row_audience"], "ding", "A5")]

# s2: slash-menu, typed-command, todo
c = wt(3, "code", 0)
b = dict(slash=rel("s2", c + 0.05))
b["menu_open"] = round(b["slash"] + 0.15, 2)
b["menu_pick"] = round(b["menu_open"] + 0.85, 2)
b["type0"] = round(b["menu_pick"] + 0.2, 2)
b["type1"] = round(b["type0"] + 1.1, 2)
b["send"] = round(b["type1"] + 0.2, 2)
b["todo_hooks"] = round(max(rel("s2", wt(3, "multiple")), b["send"] + 0.35), 2)
b["todo_scripts"] = round(max(rel("s2", wt(3, "scripts")), b["todo_hooks"] + 0.7), 2)
b["todo_shots"] = round(max(rel("s2", wt(3, "prompt")), b["todo_scripts"] + 0.7), 2)
B["s2"] = b
SFX += [(S["s2"][0], "pop", "F#6"), (S["s2"][0] + b["send"], "click", "C#6"), (S["s2"][0] + b["todo_shots"] + 0.2, "ding", "E6")]

# s3: apple-toggles
B["s3"] = dict(t_hook=rel("s3", wt(4, "hook")), t_script=rel("s3", wt(4, "script")), t_clips=rel("s3", wt(4, "clips")),
               t_voice=rel("s3", wt(4, "voiceover")), t_images=rel("s3", wt(4, "visuals")))
SFX += [(S["s3"][0], "pop", "A5"), (S["s3"][0] + B["s3"]["t_hook"], "tick", "C#6"), (S["s3"][0] + B["s3"]["t_images"], "ding", "F#6")]

# s4: typed-command, timeline
b = dict(type0=rel("s4", wt(5, "type")))
b["type1"] = round(b["type0"] + 0.75, 2)
b["send"] = round(max(b["type1"] + 0.15, rel("s4", wt(5, "command"))), 2)
b["run0"] = round(b["send"] + 0.15, 2)
b["run1"] = round(b["run0"] + 1.1, 2)
b["banner"] = round(max(b["run1"] + 0.1, rel("s4", wt(5, "claude"))), 2)
b["chip1"], b["chip2"], b["chip3"], b["chip4"] = [round(b["banner"] + 0.35 + 0.2 * i, 2) for i in range(4)]
B["s4"] = b
SFX += [(S["s4"][0], "pop", "B5"), (S["s4"][0] + b["send"], "click", "E6"), (S["s4"][0] + b["banner"], "chime", "A5")]

# s5: glass-widgets
B["s5"] = dict(claude=rel("s5", wt(6, "claude")), mcp=rel("s5", wt(6, "mcp")), ffmpeg=rel("s5", wt(6, "ffmpeg")),
               hyperframes=rel("s5", wt(6, "hyperframes") - 0.1), groq=rel("s5", wt(6, "groq") - 0.2))
SFX += [(S["s5"][0], "pop", "C#6"), (S["s5"][0] + B["s5"]["mcp"], "tick", "E6")]

# s6: tap-cta
b = dict(headline=0.35, row1=0.7, row2=0.95, row3=1.2)
b["tap1"], b["tap2"], b["tap3"] = 1.8, 2.4, 3.0
b["brief"] = 3.5
B["s6"] = b
SFX += [(S["s6"][0], "pop", "F#6"), (S["s6"][0] + b["brief"], "chime", "E6")]
SFX.sort()

# ------------------------------------------------------------------ shared CSS / JS
COMMON_CSS = """
#root { position: absolute; inset: 0; font-family: 'Inter', sans-serif; color: #FFFFFF; }
#root * { box-sizing: border-box; margin: 0; padding: 0; }
.glass { position: absolute; left: 65px; top: 300px; width: 823px; border-radius: 44px; padding: 34px 36px;
  background: rgba(255,255,255,0.16); backdrop-filter: blur(24px) saturate(130%); -webkit-backdrop-filter: blur(24px) saturate(130%);
  border: 1px solid rgba(255,255,255,0.40); box-shadow: 0 18px 50px rgba(0,0,0,0.30); }
.inner { background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.34); border-radius: 28px; }
.hd { font-weight: 900; font-size: 52px; line-height: 1.15; letter-spacing: -0.02em; }
.pill { display: inline-block; background: #FFD27A; color: #14161B; font-weight: 900; font-size: 36px; line-height: 1;
  padding: 7px 20px 9px; border-radius: 999px; letter-spacing: 0.01em; vertical-align: 5px; }
.row { display: flex; align-items: center; gap: 16px; height: 66px; padding: 0 18px; font-weight: 700; font-size: 46px; line-height: 1; }
.dot { width: 44px; height: 44px; flex: none; border-radius: 50%; border: 3px solid rgba(255,255,255,0.7); display: flex; align-items: center; justify-content: center; }
.dot svg { opacity: 0; }
.chip { display: inline-flex; align-items: center; gap: 10px; background: rgba(255,255,255,0.20); border: 1px solid rgba(255,255,255,0.45);
  border-radius: 999px; padding: 8px 26px 10px; font-weight: 800; font-size: 44px; line-height: 1; white-space: nowrap; }
.tile { --ts: 92px; width: var(--ts); height: var(--ts); flex: none; border-radius: 22%; background: #FFFFFF; overflow: hidden;
  display: flex; align-items: center; justify-content: center; border: 1px solid rgba(255,255,255,0.6); }
.tile img { width: 100%; height: 100%; object-fit: contain; display: block; }
.tile.pad img { width: 80%; height: 80%; }
.caret { display: inline-block; width: 5px; height: 44px; background: #FFD27A; vertical-align: -7px; margin-left: 3px; }
.send { width: 58px; height: 58px; flex: none; border-radius: 50%; background: #FFD27A; display: flex; align-items: center; justify-content: center; }
"""
COMMON_JS = """
const SEL = (s) => document.querySelector(s);
function popIn(tl, sel, t, d) { tl.fromTo(sel, { scale: 0.7, opacity: 0 }, { scale: 1, opacity: 1, duration: d || 0.35, ease: "back.out(1.5)" }, t); }
function fadeUp(tl, sel, t, d) { tl.fromTo(sel, { y: 18, opacity: 0 }, { y: 0, opacity: 1, duration: d || 0.4, ease: "power3.out" }, t); }
function tickOn(tl, dotSel, t) {
  tl.fromTo(dotSel, { backgroundColor: "rgba(255,210,122,0)" }, { backgroundColor: "rgba(255,210,122,1)", borderColor: "rgba(255,210,122,1)", duration: 0.15 }, t);
  tl.fromTo(dotSel + " svg", { opacity: 0, scale: 0.4 }, { opacity: 1, scale: 1, duration: 0.25, ease: "back.out(2)" }, t);
}
function typeText(tl, el, text, t0, t1) {
  const o = { n: 0 };
  tl.fromTo(o, { n: 0 }, { n: text.length, duration: Math.max(0.1, t1 - t0), ease: "none",
    onUpdate() { el.textContent = text.slice(0, Math.round(o.n)); } }, t0);
}
function countTo(tl, el, to, t0, dur) {
  const o = { n: 0 };
  tl.fromTo(o, { n: 0 }, { n: to, duration: dur, ease: "power1.out", onUpdate() { el.textContent = String(Math.round(o.n)); } }, t0);
}
function enter(tl, sel) { tl.fromTo(sel, { y: -60, opacity: 0 }, { y: 0, opacity: 1, duration: ENTER, ease: "expo.out" }, 0); }
function leave(tl, sel) { tl.to(sel, { y: -36, opacity: 0, duration: EXIT, ease: "power2.in" }, D - EXIT - 0.03); }
"""
CHECK = '<svg width="26" height="26" viewBox="0 0 26 26" fill="none"><path d="M5 14l5 5 11-12" stroke="#14161B" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
CURSOR = ('<svg width="46" height="52" viewBox="0 0 46 52"><path d="M6 4l32 22-14 3 8 17-7 3-8-17-11 10z" fill="#FFFFFF" stroke="#14161B" stroke-width="3" stroke-linejoin="round"/></svg>')
SEND = '<svg width="30" height="30" viewBox="0 0 30 30" fill="none"><path d="M15 24V7M7 14l8-8 8 8" stroke="#14161B" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def scene(sid, dur, body, js, extra=""):
    beats = json.dumps(B.get(sid, {}))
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
      const ENTER = {ENTER};
      const EXIT = {EXIT};
      const B = {beats};
{COMMON_JS}
      const tl = gsap.timeline({{ paused: true }});
{js}
      window.__timelines["{sid}"] = tl;
    }})();
  </script>
</template>
"""


def tile(logo, extra="", size=92):
    pad = " pad" if logo == "ffmpeg" else ""
    return f'<div class="tile{pad}" {extra} style="--ts:{size}px"><img src="assets/logos/{logo}.png" alt="{logo} logo"/></div>'


def dur_of(sid):
    return round(S[sid][1] - S[sid][0], 3)


# ------------------------------------------------------------------ scenes
def s1():
    body = """    <div class="glass" id="s1-p" style="height:640px">
      <h2 class="hd"><span class="pill">STEP 1</span> Tell me about your product</h2>
      <div class="inner" id="s1-drop" style="margin-top:14px;height:128px;display:flex;align-items:center;justify-content:center;gap:24px;border-style:dashed">
        <span id="s1-hint" style="font-size:40px;font-weight:700;opacity:.75">Drop here</span>
        <span class="chip" id="s1-filedone" style="opacity:0"><svg width="30" height="36" viewBox="0 0 30 36" fill="none"><path d="M4 2h14l8 8v24H4z" fill="#FFFFFF"/><path d="M18 2v8h8" stroke="#14161B" stroke-width="2.5"/></svg>brief.pdf</span>
        <div id="s1-photodone" style="opacity:0;width:84px;height:84px;border-radius:20px;background:linear-gradient(135deg,#FFD27A,#E8643A);display:flex;align-items:flex-end;justify-content:center;overflow:hidden"><svg width="84" height="84" viewBox="0 0 84 84"><circle cx="58" cy="26" r="9" fill="#FFFFFF" opacity=".9"/><path d="M0 84V58l22-22 20 20 14-12 28 24v16z" fill="#14161B" opacity=".55"/></svg></div>
      </div>
      <div style="margin-top:12px;display:flex;flex-direction:column;gap:6px">
        <div class="row" id="s1-r1"><div class="dot" id="s1-d1">""" + CHECK + """</div>Product</div>
        <div class="row" id="s1-r2"><div class="dot" id="s1-d2">""" + CHECK + """</div>Website</div>
        <div class="row" id="s1-r3"><div class="dot" id="s1-d3">""" + CHECK + """</div>Product image</div>
        <div class="row" id="s1-r4"><div class="dot" id="s1-d4">""" + CHECK + """</div>Audience</div>
      </div>
    </div>
    <div class="chip" id="s1-file" style="position:absolute;left:560px;top:830px;opacity:0"><svg width="30" height="36" viewBox="0 0 30 36" fill="none"><path d="M4 2h14l8 8v24H4z" fill="#FFFFFF"/><path d="M18 2v8h8" stroke="#14161B" stroke-width="2.5"/></svg>brief.pdf</div>
    <div id="s1-photo" style="position:absolute;left:700px;top:820px;opacity:0;width:84px;height:84px;border-radius:20px;background:linear-gradient(135deg,#FFD27A,#E8643A);overflow:hidden"><svg width="84" height="84" viewBox="0 0 84 84"><circle cx="58" cy="26" r="9" fill="#FFFFFF" opacity=".9"/><path d="M0 84V58l22-22 20 20 14-12 28 24v16z" fill="#14161B" opacity=".55"/></svg></div>
    <div id="s1-cur1" style="position:absolute;left:600px;top:850px;opacity:0">""" + CURSOR + """</div>
    <div id="s1-cur2" style="position:absolute;left:740px;top:850px;opacity:0">""" + CURSOR + """</div>"""
    js = """      enter(tl, "#s1-p");
      gsap.set(["#s1-d1","#s1-d2","#s1-d3","#s1-d4"], { backgroundColor: "rgba(255,210,122,0)" });
      // file chip + cursor dragged into the box, then the photo
      tl.fromTo("#s1-file", { x: 0, y: 0, opacity: 0 }, { opacity: 1, duration: 0.2 }, B.file0);
      tl.fromTo("#s1-cur1", { x: 20, y: 24, opacity: 0 }, { opacity: 1, duration: 0.2 }, B.file0);
      tl.to("#s1-file", { x: -400, y: -420, duration: B.file_drop - B.file0 - 0.1, ease: "power2.inOut" }, B.file0 + 0.2);
      tl.to("#s1-cur1", { x: -380, y: -396, duration: B.file_drop - B.file0 - 0.1, ease: "power2.inOut" }, B.file0 + 0.2);
      tl.to("#s1-file", { opacity: 0, scale: 0.8, duration: 0.15 }, B.file_drop);
      tl.set("#s1-hint", { opacity: 0 }, B.file_drop);
      popIn(tl, "#s1-filedone", B.file_drop);
      tl.to("#s1-cur1", { opacity: 0, duration: 0.2 }, B.file_drop + 0.15);
      tickOn(tl, "#s1-d1", B.row_product);
      tickOn(tl, "#s1-d2", B.row_website);
      tl.fromTo("#s1-photo", { x: 0, y: 0, opacity: 0 }, { opacity: 1, duration: 0.2 }, B.photo0);
      tl.fromTo("#s1-cur2", { x: 20, y: 40, opacity: 0 }, { opacity: 1, duration: 0.2 }, B.photo0);
      tl.to("#s1-photo", { x: -380, y: -380, duration: B.photo_drop - B.photo0 - 0.1, ease: "power2.inOut" }, B.photo0 + 0.2);
      tl.to("#s1-cur2", { x: -380, y: -356, duration: B.photo_drop - B.photo0 - 0.1, ease: "power2.inOut" }, B.photo0 + 0.2);
      tl.to("#s1-photo", { opacity: 0, scale: 0.8, duration: 0.15 }, B.photo_drop);
      popIn(tl, "#s1-photodone", B.photo_drop);
      tl.to("#s1-cur2", { opacity: 0, duration: 0.2 }, B.photo_drop + 0.15);
      tickOn(tl, "#s1-d3", B.row_image);
      tickOn(tl, "#s1-d4", B.row_audience);
      leave(tl, "#s1-p");"""
    return scene("s1", dur_of("s1"), body, js)


def s2():
    body = f"""    <div class="glass" id="s2-p" style="height:620px">
      <div style="display:flex;align-items:center;gap:20px">
        {tile("claude", 'id="s2-icon"', 96)}
        <h2 class="hd"><span class="pill">STEP 2</span> Claude Code</h2>
      </div>
      <div class="inner" id="s2-in" style="margin-top:16px;height:128px;padding:14px 18px;display:flex;align-items:center;gap:14px">
        <div style="flex:1;font-weight:700;font-size:42px;line-height:1.15"><span id="s2-typed"></span><span class="caret" id="s2-caret"></span></div>
        <div class="send" id="s2-send">{SEND}</div>
      </div>
      <div style="position:relative;margin-top:14px;height:300px">
        <div class="inner" id="s2-menu" style="position:absolute;left:0;top:0;width:520px;padding:10px 8px;opacity:0">
          <div class="row" id="s2-m1" style="height:56px;font-size:40px">/brief</div>
          <div class="row" id="s2-m2" style="height:56px;font-size:40px;opacity:.7">/hooks</div>
          <div class="row" id="s2-m3" style="height:56px;font-size:40px;opacity:.7">/shots</div>
        </div>
        <div id="s2-todo" style="position:absolute;left:0;top:0;width:100%;display:flex;flex-direction:column;gap:8px">
          <div class="row" id="s2-t1"><div class="dot" id="s2-d1">{CHECK}</div>Multiple hooks</div>
          <div class="row" id="s2-t2"><div class="dot" id="s2-d2">{CHECK}</div><span id="s2-n2">0</span>&nbsp;scripts</div>
          <div class="row" id="s2-t3"><div class="dot" id="s2-d3">{CHECK}</div><span id="s2-n3">0</span>&nbsp;shot prompts</div>
        </div>
      </div>
    </div>"""
    js = """      enter(tl, "#s2-p");
      gsap.set(["#s2-d1","#s2-d2","#s2-d3"], { backgroundColor: "rgba(255,210,122,0)" });
      gsap.set(["#s2-t1","#s2-t2","#s2-t3"], { opacity: 0 });
      gsap.set("#s2-caret", { opacity: 0 });
      // slash-menu: "/" typed, command list opens, one is picked
      tl.set("#s2-caret", { opacity: 1 }, B.slash);
      typeText(tl, SEL("#s2-typed"), "/", B.slash, B.slash + 0.1);
      tl.fromTo("#s2-menu", { y: -14, opacity: 0 }, { y: 0, opacity: 1, duration: 0.25, ease: "power3.out" }, B.menu_open);
      tl.to("#s2-m1", { backgroundColor: "rgba(255,210,122,0.35)", duration: 0.15 }, B.menu_pick - 0.2);
      tl.to("#s2-menu", { opacity: 0, y: -10, duration: 0.2 }, B.menu_pick);
      // typed-command
      typeText(tl, SEL("#s2-typed"), "/brief Turn this into hooks, scripts and shot prompts.", B.type0, B.type1);
      tl.to("#s2-send", { scale: 0.82, duration: 0.1, ease: "power2.in" }, B.send);
      tl.to("#s2-send", { scale: 1, duration: 0.25, ease: "back.out(2)" }, B.send + 0.1);
      tl.set("#s2-caret", { opacity: 0 }, B.send + 0.1);
      // todo: ticks as he says each result
      popIn(tl, "#s2-t1", B.todo_hooks - 0.05); tickOn(tl, "#s2-d1", B.todo_hooks);
      popIn(tl, "#s2-t2", B.todo_scripts - 0.05); countTo(tl, SEL("#s2-n2"), 5, B.todo_scripts, 0.6); tickOn(tl, "#s2-d2", B.todo_scripts + 0.5);
      popIn(tl, "#s2-t3", B.todo_shots - 0.05); countTo(tl, SEL("#s2-n3"), 35, B.todo_shots, 0.8); tickOn(tl, "#s2-d3", B.todo_shots + 0.7);
      leave(tl, "#s2-p");"""
    return scene("s2", dur_of("s2"), body, js)


def s3():
    def sw(i, label):
        return (f'<div class="row" id="s3-r{i}" style="height:72px;justify-content:space-between"><span>{label}</span>'
                f'<div id="s3-tr{i}" style="width:124px;height:72px;border-radius:36px;background:rgba(255,255,255,0.30);position:relative;flex:none">'
                f'<div id="s3-kn{i}" style="position:absolute;left:4px;top:4px;width:64px;height:64px;border-radius:50%;background:#fff;box-shadow:0 3px 8px rgba(0,0,0,.35)"></div></div></div>')
    body = f"""    <div class="glass" id="s3-p" style="height:640px">
      <h2 class="hd"><span class="pill">STEP 3</span> Generate your assets</h2>
      <div style="margin-top:14px;display:flex;flex-direction:column;gap:8px">
        {sw(1, "Strongest hook")}{sw(2, "Strongest script")}{sw(3, "Video clips")}{sw(4, "Voiceover")}{sw(5, "Images")}
      </div>
    </div>"""
    js = """      enter(tl, "#s3-p");
      const T = [B.t_hook, B.t_script, B.t_clips, B.t_voice, B.t_images];
      T.forEach((t, i) => {
        const n = i + 1;
        tl.to("#s3-kn" + n, { x: 52, duration: 0.3, ease: "power3.out" }, t);
        tl.to("#s3-tr" + n, { backgroundColor: "#34C759", duration: 0.3 }, t);
      });
      leave(tl, "#s3-p");"""
    return scene("s3", dur_of("s3"), body, js)


def s4():
    body = f"""    <div class="glass" id="s4-p" style="height:640px">
      <h2 class="hd"><span class="pill">STEP 4</span> Paste and type one command</h2>
      <div class="inner" style="margin-top:14px;height:88px;padding:0 16px 0 24px;display:flex;align-items:center;gap:14px">
        <div style="flex:1;font-weight:700;font-size:46px"><span id="s4-typed"></span><span class="caret" id="s4-caret"></span></div>
        <div class="send" id="s4-send">{SEND}</div>
      </div>
      <div style="position:relative;margin-top:14px;height:290px">
        <div id="s4-tl" style="position:absolute;inset:0;opacity:0">
          <div class="inner" style="position:absolute;left:0;top:0;width:100%;height:196px;padding:16px 18px;overflow:hidden">
            <div style="position:relative;height:100%">
              <div id="s4-b1" style="position:absolute;left:0;top:0;height:46px;width:44%;border-radius:12px;background:rgba(255,255,255,.42)"></div>
              <div id="s4-b2" style="position:absolute;left:44%;top:0;height:46px;width:30%;border-radius:12px;background:rgba(255,255,255,.30)"></div>
              <div id="s4-b3" style="position:absolute;left:0;top:62px;height:46px;width:78%;border-radius:12px;background:rgba(255,210,122,.55)"></div>
              <div id="s4-b4" style="position:absolute;left:6%;top:124px;height:46px;width:56%;border-radius:12px;background:rgba(255,255,255,.25)"></div>
              <div id="s4-head" style="position:absolute;left:0;top:-6px;width:5px;height:176px;border-radius:3px;background:#FFFFFF"></div>
            </div>
          </div>
          <div class="inner" style="position:absolute;left:0;top:212px;width:100%;height:68px;padding:12px 18px;display:flex;align-items:center;gap:16px">
            <div style="flex:1;height:22px;border-radius:11px;background:rgba(255,255,255,.25);overflow:hidden"><div id="s4-fill" style="height:100%;width:0%;background:#FFD27A;border-radius:11px"></div></div>
            <div id="s4-pct" style="width:96px;text-align:right;font-weight:900;font-size:40px">0%</div>
          </div>
        </div>
        <div id="s4-done" style="position:absolute;inset:0;opacity:0">
          <div class="inner" id="s4-banner" style="height:96px;padding:0 24px;display:flex;align-items:center;gap:20px;background:rgba(255,210,122,.30)">
            <div style="width:50px;height:70px;border-radius:12px;background:#14161B;display:flex;align-items:center;justify-content:center"><svg width="22" height="26" viewBox="0 0 22 26"><path d="M3 2l17 11L3 24z" fill="#FFD27A"/></svg></div>
            <div style="font-weight:900;font-size:56px">Finished ad</div>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:16px">
            <span class="chip" id="s4-c1">Captions</span><span class="chip" id="s4-c2">Cuts</span><span class="chip" id="s4-c3">Sound</span><span class="chip" id="s4-c4">Real product</span>
          </div>
        </div>
      </div>
    </div>"""
    js = """      enter(tl, "#s4-p");
      gsap.set("#s4-caret", { opacity: 0 });
      gsap.set(["#s4-c1","#s4-c2","#s4-c3","#s4-c4"], { opacity: 0 });
      tl.set("#s4-caret", { opacity: 1 }, B.type0);
      typeText(tl, SEL("#s4-typed"), "assemble", B.type0, B.type1);
      tl.to("#s4-send", { scale: 0.82, duration: 0.1, ease: "power2.in" }, B.send);
      tl.to("#s4-send", { scale: 1, duration: 0.25, ease: "back.out(2)" }, B.send + 0.1);
      tl.set("#s4-caret", { opacity: 0 }, B.send + 0.1);
      // timeline: playhead runs across the tracks while the render bar fills to 100%
      tl.to("#s4-tl", { opacity: 1, duration: 0.2 }, B.run0 - 0.05);
      const run = B.run1 - B.run0;
      tl.fromTo("#s4-head", { x: 0 }, { x: 640, duration: run, ease: "none" }, B.run0);
      tl.fromTo("#s4-fill", { width: "0%" }, { width: "100%", duration: run, ease: "none" }, B.run0);
      const pc = { n: 0 };
      tl.fromTo(pc, { n: 0 }, { n: 100, duration: run, ease: "none", onUpdate() { SEL("#s4-pct").textContent = Math.round(pc.n) + "%"; } }, B.run0);
      // finished ad banner slides in, chips tick in
      tl.to("#s4-tl", { opacity: 0, duration: 0.2 }, B.banner - 0.05);
      tl.fromTo("#s4-done", { y: -70, opacity: 0 }, { y: 0, opacity: 1, duration: 0.45, ease: "expo.out" }, B.banner);
      popIn(tl, "#s4-c1", B.chip1); popIn(tl, "#s4-c2", B.chip2); popIn(tl, "#s4-c3", B.chip3); popIn(tl, "#s4-c4", B.chip4);
      leave(tl, "#s4-p");"""
    return scene("s4", dur_of("s4"), body, js)


def s5():
    def row(i, logo, name, job):
        return (f'<div class="inner" id="s5-r{i}" style="display:flex;align-items:center;gap:16px;height:108px;padding:8px 18px 8px 10px">'
                f'{tile(logo, "", 88)}<div style="font-weight:700;font-size:42px;line-height:1.08;letter-spacing:-0.01em"><b style="font-weight:900">{name}:</b> {job}</div></div>')
    body = f"""    <div class="glass" id="s5-p" style="height:660px;padding:30px 30px">
      <div style="display:flex;align-items:flex-end;justify-content:space-between;gap:16px">
        <h2 class="hd" style="font-size:50px;line-height:1.1">Claude Code + MCP + AI automation</h2>
        <span class="chip" id="s5-mcp">MCP</span>
      </div>
      <div style="margin-top:14px;display:flex;flex-direction:column;gap:10px">
        {row(1, "claude", "Claude Code", "writes the scripts")}
        {row(2, "ffmpeg", "FFmpeg", "cuts and joins clips")}
        {row(3, "hyperframes", "HyperFrames", "captions and motion graphics")}
        {row(4, "groq", "Groq", "times captions to the voice")}
      </div>
    </div>"""
    js = """      enter(tl, "#s5-p");
      gsap.set(["#s5-r1","#s5-r2","#s5-r3","#s5-r4","#s5-mcp"], { opacity: 0 });
      popIn(tl, "#s5-r1", B.claude); popIn(tl, "#s5-mcp", B.mcp);
      popIn(tl, "#s5-r2", B.ffmpeg); popIn(tl, "#s5-r3", B.hyperframes); popIn(tl, "#s5-r4", B.groq);
      leave(tl, "#s5-p");"""
    return scene("s5", dur_of("s5"), body, js)


def s6():
    def row(i, label):
        return (f'<div class="inner row" id="s6-r{i}" style="height:84px;justify-content:space-between;padding:0 26px;font-size:50px"><span>{label}</span>'
                f'<svg width="22" height="34" viewBox="0 0 22 34" fill="none"><path d="M4 4l14 13L4 30" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg></div>')
    body = f"""    <div class="glass" id="s6-p" style="height:640px">
      <h2 class="hd" id="s6-h" style="font-size:64px">Want ads like this?</h2>
      <div style="margin-top:18px;display:flex;flex-direction:column;gap:10px">
        {row(1, "Check my portfolio")}{row(2, "Email")}{row(3, "WhatsApp")}
      </div>
      <div id="s6-nb" style="margin-top:22px;font-weight:700;font-size:44px;line-height:1.2;opacity:0">No brief yet? Tell me what you sell, I'll bring the ideas.</div>
    </div>
    <div id="s6-cur" style="position:absolute;left:0;top:0;opacity:0">{CURSOR}</div>
    <div id="s6-rip1" style="position:absolute;left:0;top:0;width:70px;height:70px;border-radius:50%;border:4px solid #FFD27A;opacity:0"></div>
    <div id="s6-rip2" style="position:absolute;left:0;top:0;width:70px;height:70px;border-radius:50%;border:4px solid #FFD27A;opacity:0"></div>
    <div id="s6-rip3" style="position:absolute;left:0;top:0;width:70px;height:70px;border-radius:50%;border:4px solid #FFD27A;opacity:0"></div>"""
    js = """      enter(tl, "#s6-p");
      gsap.set(["#s6-h","#s6-r1","#s6-r2","#s6-r3"], { opacity: 0 });
      fadeUp(tl, "#s6-h", B.headline);
      fadeUp(tl, "#s6-r1", B.row1); fadeUp(tl, "#s6-r2", B.row2); fadeUp(tl, "#s6-r3", B.row3);
      // tap-cta: a cursor taps each row in turn
      const rows = [["#s6-r1", B.tap1, "#s6-rip1"], ["#s6-r2", B.tap2, "#s6-rip2"], ["#s6-r3", B.tap3, "#s6-rip3"]];
      const ys = [468, 562, 656];
      gsap.set("#s6-cur", { x: 800, y: 420 });
      rows.forEach(([sel, t, rip], i) => {
        const y = ys[i];
        tl.to("#s6-cur", { opacity: 1, x: 700, y: y, duration: 0.35, ease: "power2.inOut" }, t - 0.4);
        tl.fromTo(rip, { x: 690, y: y - 8, scale: 0.4, opacity: 0.9 }, { scale: 1.4, opacity: 0, duration: 0.45, ease: "power2.out" }, t);
        tl.to(sel, { backgroundColor: "rgba(255,210,122,0.38)", duration: 0.15 }, t);
        tl.to(sel, { backgroundColor: "rgba(255,255,255,0.14)", duration: 0.4 }, t + 0.5);
      });
      tl.to("#s6-cur", { opacity: 0, duration: 0.25 }, B.tap3 + 0.45);
      fadeUp(tl, "#s6-nb", B.brief);"""
    s = scene("s6", dur_of("s6"), body, js)
    return s  # the end card holds to the last frame: no leave()


def captions(total):
    groups = []
    for ln in range(1, 8):
        ws = LINES[ln]["words"]
        cur, gs = [], []
        for w in ws:
            cur.append(w)
            if len(cur) >= 3 or re.search(r"[.?!,]$", w["w"]):
                gs.append(cur)
                cur = []
        if cur:
            gs.append(cur)
        if len(gs) > 1 and len(gs[-1]) == 1 and len(gs[-2]) < 3:
            gs[-2] += gs.pop()
        line_end = LINES[ln]["offset"] + LINES[ln]["length"] - 0.10 + 0.05
        for gi, g in enumerate(gs):
            gend = gs[gi + 1][0]["t"] if gi + 1 < len(gs) else line_end
            groups.append(dict(start=g[0]["t"], end=round(gend, 3), words=g))
    extra = f"""
.cg {{ position: absolute; left: 65px; width: 823px; top: {CAPTION_Y}px; text-align: center; }}
.cp {{ display: inline-block; background: #101114; color: #FFFFFF; border-radius: 44px; padding: 14px 32px 18px;
  font-weight: 900; font-size: 60px; line-height: 1; letter-spacing: -0.01em; white-space: nowrap; }}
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
    return scene("cap", total, "\n".join(html), "\n".join(js), extra)


BUILD = {"s1": s1, "s2": s2, "s3": s3, "s4": s4, "s5": s5, "s6": s6}
hosts = []
for sid, fn in BUILD.items():
    (V2 / "compositions" / f"{sid}.html").write_text(fn())
    hosts.append(f'    <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{S[sid][0]}" '
                 f'data-duration="{dur_of(sid)}" data-track-index="1" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>')
(V2 / "compositions" / "cap.html").write_text(captions(TOTAL))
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
      <video id="avatar" class="clip" src="assets/base-v2.mp4" data-start="0" data-duration="{TOTAL}" data-track-index="0" muted playsinline></video>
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
(V2 / "index.html").write_text(index)
(ROOT / "output" / "ai-ad-portfolio" / "timing" / "sfx-v2.json").write_text(
    json.dumps(dict(total=TOTAL, events=[dict(t=round(t, 3), kind=k, note=n) for t, k, n in SFX], windows=S, beats=B), indent=1) + "\n")
print("built", V2, "scenes", {k: (round(v[0], 2), round(v[1], 2)) for k, v in S.items()}, "sfx", len(SFX))
