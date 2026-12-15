#!/usr/bin/env python3
"""Build the HyperFrames overlay-card project in output/cards/ from scripts/card_timings.json.

Re-time the cards by editing card_timings.json, then run:
    python3 scripts/build_cards.py
Logos are used exactly as supplied (copied byte-for-byte from assets/portfolio/logos/); nothing
here draws or recreates a logo.
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
T = json.loads((ROOT / "scripts" / "card_timings.json").read_text())
OUT = ROOT / T["project"]
W, H, FPS = T["canvas"]["width"], T["canvas"]["height"], T["canvas"]["fps"]
TOTAL = T["total_duration_s"]
ENTER, EXIT = T["motion"]["enter_s"], T["motion"]["exit_s"]

COPY = {c["id"]: c.get("copy", {}) for c in T["cards"]}
LOGOS = ["claude", "ffmpeg", "hyperframes", "groq"]
(OUT / "assets" / "logos").mkdir(parents=True, exist_ok=True)
(OUT / "compositions").mkdir(parents=True, exist_ok=True)
for n in LOGOS:  # byte-for-byte copies, no processing
    shutil.copyfile(ROOT / "assets" / "portfolio" / "logos" / f"{n}.png", OUT / "assets" / "logos" / f"{n}.png")

COMMON_CSS = """
#root { position: absolute; inset: 0; font-family: 'Inter', sans-serif; color: #15151A; }
#root * { box-sizing: border-box; margin: 0; padding: 0; }
.mask { position: absolute; left: 0; top: 290px; width: 1080px; height: 720px; overflow: hidden; }
.card { position: absolute; left: 65px; top: 0; width: 823px; background: #F5F2EB; border-radius: 44px; padding: 28px; }
.hd { font-weight: 900; font-size: 64px; line-height: 1.25; letter-spacing: -0.02em; }
.badge { display: inline-block; background: #15151A; color: #FFFFFF; font-weight: 900; font-size: 56px; line-height: 1.1;
  padding: 2px 24px 4px; border-radius: 999px; letter-spacing: 0; vertical-align: 4px; }
.chips { display: flex; flex-wrap: wrap; gap: 12px; }
.chip { display: inline-flex; align-items: center; background: #FFFFFF; border: 4px solid #15151A; border-radius: 999px;
  padding: 6px 24px; font-weight: 900; font-size: 56px; line-height: 1.05; white-space: nowrap; }
.tile { --ts: 100px; width: var(--ts); height: var(--ts); flex: none; border-radius: 22%; background: #FFFFFF;
  border: 3px solid #15151A; overflow: hidden; display: flex; align-items: center; justify-content: center; }
.tile img { width: 100%; height: 100%; object-fit: contain; display: block; }
.tile.pad img { width: 80%; height: 80%; }
.chat { display: flex; align-items: flex-end; gap: 16px; background: #FFFFFF; border: 4px solid #15151A; border-radius: 32px; padding: 16px 16px 16px 24px; }
.chat .txt { flex: 1; font-weight: 700; font-size: 56px; line-height: 1.15; }
.caret { display: inline-block; width: 6px; height: 52px; background: #E8643A; vertical-align: -8px; margin-left: 3px; }
.send { width: 64px; height: 64px; flex: none; border-radius: 50%; background: #15151A; display: flex; align-items: center; justify-content: center; }
"""

COMMON_JS = """
const SEL = (s) => document.querySelector(s);
function slideIn(tl, sel, t) { tl.fromTo(sel, { yPercent: -105 }, { yPercent: 0, duration: ENTER, ease: "expo.out" }, t); }
function slideOut(tl, sel, t) { tl.to(sel, { yPercent: -105, duration: EXIT, ease: "power3.in" }, t); }
function pop(tl, sel, t, d) { tl.fromTo(sel, { scale: 0.6, opacity: 0 }, { scale: 1, opacity: 1, duration: d || 0.4, ease: "back.out(1.5)" }, t); }
function typeText(tl, el, text, t0, t1) {
  const o = { n: 0 };
  tl.fromTo(o, { n: 0 }, { n: text.length, duration: Math.max(0.1, t1 - t0), ease: "none",
    onUpdate() { el.textContent = text.slice(0, Math.round(o.n)); } }, t0);
}
function countTo(tl, el, to, t0, dur) {
  const o = { n: 0 };
  tl.fromTo(o, { n: 0 }, { n: to, duration: dur, ease: "power1.out",
    onUpdate() { el.textContent = String(Math.round(o.n)); } }, t0);
}
"""

SEND_SVG = ('<svg width="34" height="34" viewBox="0 0 34 34" fill="none"><path d="M17 27V8M8 16l9-9 9 9" '
            'stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
CHECK_SVG = ('<svg width="40" height="40" viewBox="0 0 40 40" fill="none"><path d="M9 21l8 8 14-17" stroke="#FFFFFF" '
             'stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def scene(cid, dur, beats, body, js, extra_css=""):
    return f"""<template>
  <style>
{COMMON_CSS}
{extra_css}
  </style>
  <div id="root" data-composition-id="{cid}" data-width="{W}" data-height="{H}">
{body}
  </div>
  <script>
    (function () {{
      const D = {dur};
      const ENTER = {ENTER};
      const EXIT = {EXIT};
      const B = {json.dumps(beats)};
{COMMON_JS}
      const tl = gsap.timeline({{ paused: true }});
{js}
      slideOut(tl, "#{cid}-card", D - EXIT - 0.03);
      window.__timelines["{cid}"] = tl;
    }})();
  </script>
</template>
"""


def tile(logo, extra="", size=None):
    pad = " pad" if logo == "ffmpeg" else ""
    style = f' style="--ts:{size}px"' if size else ""
    return f'<div class="tile{pad}" {extra}{style}><img src="assets/logos/{logo}.png" alt="{logo} logo"/></div>'


# ---------------------------------------------------------------- scene bodies
def c1(cid, dur, b):
    body = f"""    <div class="mask" data-layout-allow-overflow>
      <div class="card" id="{cid}-card">
        <h2 class="hd"><span class="badge">STEP 1:</span> Tell me about your product</h2>
        <div class="chips" style="margin-top:22px">
          <span class="chip" id="{cid}-chip1">Product</span><span class="chip" id="{cid}-chip2">Website</span>
          <span class="chip" id="{cid}-chip3">Product image</span><span class="chip" id="{cid}-chip4">Audience</span>
        </div>
      </div>
    </div>"""
    js = f"""      slideIn(tl, "#{cid}-card", 0);
      pop(tl, "#{cid}-chip1", B.chip_product);
      pop(tl, "#{cid}-chip2", B.chip_website);
      pop(tl, "#{cid}-chip3", B.chip_image);
      pop(tl, "#{cid}-chip4", B.chip_audience);"""
    return scene(cid, dur, b, body, js)


def c2(cid, dur, b):
    body = f"""    <div class="mask" data-layout-allow-overflow>
      <div class="card" id="{cid}-card">
        <div style="display:flex;align-items:center;justify-content:space-between;white-space:nowrap">
          <h2 class="hd" style="font-size:60px"><span class="badge">STEP 2:</span> Claude Code</h2>
          {tile("claude", f'id="{cid}-tile"', 100)}
        </div>
        <div class="chat" id="{cid}-chat" style="margin-top:16px;height:244px">
          <div class="txt"><span id="{cid}-typed"></span><span class="caret" id="{cid}-caret"></span></div>
          <div class="send" id="{cid}-send">{SEND_SVG}</div>
        </div>
        <div style="margin-top:14px;display:flex;flex-direction:column;gap:10px;align-items:flex-start">
          <span class="chip" id="{cid}-k1">Multiple hooks</span>
          <span class="chip" id="{cid}-k2"><span id="{cid}-n2">0</span>&nbsp;scripts</span>
          <span class="chip" id="{cid}-k3"><span id="{cid}-n3">0</span>&nbsp;shot prompts</span>
        </div>
      </div>
    </div>"""
    js = f"""      slideIn(tl, "#{cid}-card", 0);
      tl.fromTo("#{cid}-tile", {{ scale: 0, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.5, ease: "back.out(1.6)" }}, B.tile);
      pop(tl, "#{cid}-chat", B.chat_in);
      typeText(tl, SEL("#{cid}-typed"), "Turn this into hooks, scripts and shot prompts.", B.type_start, B.type_end);
      tl.to("#{cid}-send", {{ scale: 0.82, duration: 0.1, ease: "power2.in" }}, B.type_end + 0.1);
      tl.to("#{cid}-send", {{ scale: 1, duration: 0.25, ease: "back.out(2)" }}, B.type_end + 0.2);
      tl.to("#{cid}-caret", {{ opacity: 0, duration: 0.1 }}, B.type_end + 0.15);
      pop(tl, "#{cid}-k1", B.hooks);
      pop(tl, "#{cid}-k2", B.scripts);
      countTo(tl, SEL("#{cid}-n2"), 5, B.scripts, B.count_s);
      pop(tl, "#{cid}-k3", B.shots);
      countTo(tl, SEL("#{cid}-n3"), 35, B.shots, B.count_s);"""
    return scene(cid, dur, b, body, js)


def c3(cid, dur, b):
    extra = f"""
#{cid}-slot {{ position: relative; height: 370px; margin-top: 14px; }}
#{cid}-slot .abs {{ position: absolute; left: 0; }}
.script {{ width: 100%; height: 88px; background: #FFFFFF; border: 4px solid #15151A; border-radius: 28px;
  display: flex; align-items: center; justify-content: space-between; padding: 0 20px 0 28px; font-weight: 900; font-size: 56px; }}
.tick {{ width: 60px; height: 60px; border-radius: 50%; background: #15151A; display: flex; align-items: center; justify-content: center; }}
.label {{ background: #15151A; color: #FFFFFF; border-radius: 999px; padding: 6px 26px 8px; font-weight: 900; font-size: 56px; line-height: 1.05; white-space: nowrap; }}
"""
    body = f"""    <div class="mask" data-layout-allow-overflow>
      <div class="card" id="{cid}-card">
        <h2 class="hd"><span class="badge">STEP 3:</span> Generate your assets</h2>
        <div id="{cid}-slot">
          <div class="abs script" id="{cid}-s1" style="top:0"><span>Script 1</span></div>
          <div class="abs script" id="{cid}-s2" style="top:100px"><span>Script 2</span><div class="tick" id="{cid}-tick">{CHECK_SVG}</div></div>
          <div class="abs script" id="{cid}-s3" style="top:200px"><span>Script 3</span></div>
          <div class="abs label" id="{cid}-label" style="top:100px">Strongest hook + script</div>
          <div class="abs chips" id="{cid}-chips" style="top:196px;width:100%">
            <span class="chip" id="{cid}-ch1">Video clips</span><span class="chip" id="{cid}-ch2">Voiceover</span>
            <span class="chip" id="{cid}-ch3">Images</span>
          </div>
        </div>
      </div>
    </div>"""
    js = f"""      slideIn(tl, "#{cid}-card", 0);
      pop(tl, "#{cid}-s1", B.s1); pop(tl, "#{cid}-s2", B.s2); pop(tl, "#{cid}-s3", B.s3);
      gsap.set("#{cid}-tick", {{ scale: 0, opacity: 0 }});
      gsap.set("#{cid}-label", {{ opacity: 0 }});
      tl.to("#{cid}-s1", {{ opacity: 0, scale: 0.94, duration: 0.35, ease: "power2.in" }}, B.pick);
      tl.to("#{cid}-s3", {{ opacity: 0, scale: 0.94, duration: 0.35, ease: "power2.in" }}, B.pick);
      tl.to("#{cid}-s2", {{ y: -100, duration: 0.45, ease: "power2.inOut" }}, B.pick + 0.2);
      tl.fromTo("#{cid}-tick", {{ scale: 0, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.4, ease: "back.out(1.8)" }}, B.check);
      tl.fromTo("#{cid}-label", {{ scale: 0.8, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.4, ease: "back.out(1.4)" }}, B.label);
      pop(tl, "#{cid}-ch1", B.clips); pop(tl, "#{cid}-ch2", B.voiceover); pop(tl, "#{cid}-ch3", B.images);"""
    return scene(cid, dur, b, body, js, extra)


def c4(cid, dur, b):
    extra = f"""
#{cid}-slot {{ position: relative; height: 372px; margin-top: 14px; }}
#{cid}-p1, #{cid}-p2 {{ position: absolute; left: 0; top: 0; width: 100%; }}
.tab {{ display: inline-block; background: #15151A; color: #FFFFFF; font-weight: 900; font-size: 56px; line-height: 1.05;
  padding: 6px 26px 8px; border-radius: 28px 28px 0 0; }}
.fbody {{ background: #FFFFFF; border: 4px solid #15151A; border-radius: 0 28px 28px 28px; padding: 14px; min-height: 172px; }}
.file {{ display: inline-flex; align-items: center; gap: 10px; background: #F5F2EB; border: 4px solid #15151A; border-radius: 18px;
  padding: 6px 20px; font-weight: 900; font-size: 56px; line-height: 1.05; }}
.thumb {{ width: 60px; height: 100px; background: #15151A; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex: none; }}
.fin {{ display: flex; align-items: center; gap: 22px; background: #FFFFFF; border: 4px solid #15151A; border-radius: 28px; padding: 14px 24px; font-weight: 900; font-size: 56px; width: 100%; }}
"""
    body = f"""    <div class="mask" data-layout-allow-overflow>
      <div class="card" id="{cid}-card">
        <h2 class="hd"><span class="badge">STEP 4:</span> Paste and type one command</h2>
        <div id="{cid}-slot">
          <div id="{cid}-p1">
            <div id="{cid}-folder">
              <div class="tab">assets</div>
              <div class="fbody chips">
                <span class="file" id="{cid}-f1">clips</span><span class="file" id="{cid}-f2">voiceover</span><span class="file" id="{cid}-f3">images</span>
              </div>
            </div>
            <div class="chat" id="{cid}-chat" style="margin-top:12px">
              <div class="txt"><span id="{cid}-typed"></span><span class="caret" id="{cid}-caret"></span></div>
              <div class="send" id="{cid}-send">{SEND_SVG}</div>
            </div>
          </div>
          <div id="{cid}-p2">
            <div class="fin" id="{cid}-fin">
              <div class="thumb"><svg width="26" height="30" viewBox="0 0 26 30"><path d="M4 3l19 12L4 27z" fill="#FFFFFF"/></svg></div>
              <span>Finished ad</span>
            </div>
            <div class="chips" style="margin-top:14px">
              <span class="chip" id="{cid}-k1">Captions</span><span class="chip" id="{cid}-k2">Cuts</span>
              <span class="chip" id="{cid}-k3">Sound</span><span class="chip" id="{cid}-k4">Real product</span>
            </div>
          </div>
        </div>
      </div>
    </div>"""
    js = f"""      slideIn(tl, "#{cid}-card", 0);
            pop(tl, "#{cid}-folder", B.folder);
      pop(tl, "#{cid}-f1", B.f1); pop(tl, "#{cid}-f2", B.f2); pop(tl, "#{cid}-f3", B.f3);
      pop(tl, "#{cid}-chat", B.chat_in);
      typeText(tl, SEL("#{cid}-typed"), "assemble", B.type_start, B.type_end);
      tl.to("#{cid}-send", {{ scale: 0.82, duration: 0.1, ease: "power2.in" }}, B.type_end + 0.1);
      tl.to("#{cid}-send", {{ scale: 1, duration: 0.25, ease: "back.out(2)" }}, B.type_end + 0.2);
      tl.to("#{cid}-caret", {{ opacity: 0, duration: 0.1 }}, B.type_end + 0.15);
      tl.to("#{cid}-p1", {{ opacity: 0, duration: 0.3, ease: "power2.in" }}, B.swap);
      pop(tl, "#{cid}-fin", B.finished);
      pop(tl, "#{cid}-k1", B.captions); pop(tl, "#{cid}-k2", B.cuts); pop(tl, "#{cid}-k3", B.sound); pop(tl, "#{cid}-k4", B.real_product);"""
    return scene(cid, dur, b, body, js, extra)


def c5(cid, dur, b):
    extra = """
.row { display: flex; align-items: center; gap: 12px; background: #FFFFFF; border: 3px solid #15151A; border-radius: 24px; padding: 3px 14px 3px 4px; width: 100%; }
.row .tile { --ts: 64px; }
.row .t { font-weight: 700; font-size: 56px; line-height: 1.0; letter-spacing: -0.02em; }
.row .t b { font-weight: 900; }
"""
    rows = COPY[cid]["rows"]

    def row(i, logo, name, job):
        return (f'<div class="row" id="{cid}-r{i}">{tile(logo)}<div class="t"><b>{name}:</b> {job}</div></div>')
    rows_html = "\n          ".join(row(i + 1, *r) for i, r in enumerate(rows))
    body = f"""    <div class="mask" data-layout-allow-overflow>
      <div class="card" id="{cid}-card" style="padding:22px 24px">
        <div style="display:flex;align-items:flex-end;justify-content:space-between;gap:16px">
          <h2 class="hd" style="font-size:56px;line-height:1.1">Claude Code + MCP + AI automation</h2>
          <span class="chip" id="{cid}-mcp">MCP</span>
        </div>
        <div style="display:flex;flex-direction:column;gap:8px;margin-top:12px">
          {rows_html}
        </div>
      </div>
    </div>"""
    js = f"""      slideIn(tl, "#{cid}-card", 0);
      pop(tl, "#{cid}-r1", B.claude); pop(tl, "#{cid}-mcp", B.mcp);
      pop(tl, "#{cid}-r2", B.ffmpeg); pop(tl, "#{cid}-r3", B.hyperframes); pop(tl, "#{cid}-r4", B.groq);"""
    return scene(cid, dur, b, body, js, extra)


def c6(cid, dur, b):
    L = [x.replace("&", "&amp;").replace("<", "&lt;") for x in COPY[cid]["lines"]]
    extra = f"""
#{cid}-panel {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; background: #101114; }}
#{cid}-stack {{ position: absolute; left: 65px; top: 340px; width: 823px; display: flex; flex-direction: column; gap: 34px; }}
.eh {{ font-weight: 900; font-size: 120px; line-height: 1.02; letter-spacing: -0.03em; color: #FFFFFF; }}
.et {{ font-weight: 700; font-size: 56px; line-height: 1.2; color: #FFFFFF; }}
.eu {{ font-weight: 900; font-size: 56px; line-height: 1.15; color: #FF8A5B; letter-spacing: -0.03em; white-space: nowrap; }}
.es {{ font-weight: 700; font-size: 56px; line-height: 1.2; color: #C9C9D1; }}
"""
    body = f"""    <div id="{cid}-panel" data-layout-allow-overflow></div>
    <div id="{cid}-stack">
      <div class="eh" id="{cid}-l1">{L[0]}</div>
      <div class="eu" id="{cid}-l2">{L[1]}</div>
      <div class="et" id="{cid}-l3">{L[2]}</div>
      <div class="et" id="{cid}-l4" style="color:#C9C9D1">{L[3]}</div>
    </div>"""
    js = f"""      tl.fromTo("#{cid}-panel", {{ yPercent: -100 }}, {{ yPercent: 0, duration: ENTER, ease: "expo.out" }}, 0);
      [["l1", B.headline], ["l2", B.portfolio], ["l3", B.email], ["l4", B.nobrief]].forEach(([id, t]) => {{
        tl.fromTo("#{cid}-" + id, {{ y: -50, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.5, ease: "expo.out" }}, t);
      }});"""
    # end card holds to the last frame: no slide-out; override scene() exit by a custom wrapper
    s = scene(cid, dur, b, body, js, extra)
    return s.replace(f'      slideOut(tl, "#{cid}-card", D - EXIT - 0.03);\n', "")


def captions_scene(groups, total):
    """Word-by-word captions: one pill per phrase (max 3 words), active word highlighted.
    Sits at y 1030, inside x 65-888, below the cards and above the speaker's face."""
    cid = "cap"
    extra = """
.cg { position: absolute; left: 65px; width: 823px; top: 1030px; text-align: center; }
.pill { display: inline-block; background: #101114; color: #FFFFFF; border-radius: 44px; padding: 14px 32px 18px;
  font-weight: 900; font-size: 60px; line-height: 1; letter-spacing: -0.01em; white-space: nowrap; }
.pill .w { color: #FFFFFF; }
"""
    html, js = [], []
    for gi, g in enumerate(groups):
        ws = "".join(f'<span class="w" id="cap-{gi}-{wi}">{w["w"]}</span> ' for wi, w in enumerate(g["words"])).rstrip()
        html.append(f'    <div class="cg" id="cap-g{gi}"><span class="pill">{ws}</span></div>')
        js.append(f'      gsap.set("#cap-g{gi}", {{ autoAlpha: 0 }});')
        js.append(f'      tl.set("#cap-g{gi}", {{ autoAlpha: 1 }}, {g["start"]});')
        js.append(f'      tl.set("#cap-g{gi}", {{ autoAlpha: 0 }}, {max(g["start"] + 0.1, g["end"])});')
        for wi, w in enumerate(g["words"]):
            t_on = w["t"]
            t_off = g["words"][wi + 1]["t"] if wi + 1 < len(g["words"]) else g["end"]
            js.append(f'      tl.fromTo("#cap-{gi}-{wi}", {{ color: "#FFFFFF" }}, {{ color: "#FFD27A", duration: 0.05 }}, {t_on});')
            js.append(f'      tl.to("#cap-{gi}-{wi}", {{ color: "#FFFFFF", duration: 0.05 }}, {max(t_on + 0.1, t_off - 0.02)});')
    s = scene(cid, total, {}, "\n".join(html), "\n".join(js), extra)
    return s.replace(f'      slideOut(tl, "#{cid}-card", D - EXIT - 0.03);\n', "")


BUILDERS = {"c1": c1, "c2": c2, "c3": c3, "c4": c4, "c5": c5, "c6": c6}

hosts = []
for c in T["cards"]:
    dur = round(c["end"] - c["start"], 3)
    (OUT / "compositions" / f"{c['id']}.html").write_text(BUILDERS[c["id"]](c["id"], dur, c["beats"]))
    hosts.append(
        f'    <div id="{c["id"]}" data-composition-id="{c["id"]}" data-composition-src="compositions/{c["id"]}.html" '
        f'data-start="{c["start"]}" data-duration="{dur}" data-track-index="1" data-track-kind="graphics" '
        f'data-width="{W}" data-height="{H}"></div>'
    )

CAPS = T.get("captions")
if CAPS:
    (OUT / "compositions" / "cap.html").write_text(captions_scene(CAPS, TOTAL))
    hosts.append(
        f'    <div id="cap" data-composition-id="cap" data-composition-src="compositions/cap.html" '
        f'data-start="0" data-duration="{TOTAL}" data-track-index="2" data-track-kind="captions" '
        f'data-width="{W}" data-height="{H}"></div>'
    )
elif (OUT / "compositions" / "cap.html").exists():
    (OUT / "compositions" / "cap.html").unlink()

index = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: #00FF00; }}
      #bg {{ position: absolute; inset: 0; background: #00FF00; }}
      #cap {{ z-index: 10; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="{W}" data-height="{H}">
      <div id="bg" data-layout-ignore></div>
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
(OUT / "index.html").write_text(index)
print("built", OUT, [c["id"] for c in T["cards"]])
