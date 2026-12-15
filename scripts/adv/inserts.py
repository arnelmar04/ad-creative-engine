"""Scene inserts: 2 to 4 s full-screen cutaways. The voice and the captions continue; the avatar is hidden only while an insert is on.

Types: kinetic-text, iso-explainer, data-story, photo-promo, walkthrough, ai-glow, minimal-scene.
Config (project.json, key `inserts`, separate from `scenes` so existing videos are untouched):

    {"id": "i1", "type": "kinetic-text", "start": {"line": 3, "word": "hooks", "nth": 0, "offset": 0.0}, "seconds": 3.0, ...fields of the type}

`id` is i<number>. Every graphic that carries meaning is marked class `ic` and must stay inside the safe box (checked by safezone.js);
the full-screen background is the only thing allowed outside it. Numbers and photos come only from the owner (never invented).
Each builder returns (body_html, js, extra_css, sfx) where sfx is a list of (relative_seconds, kind, label).
"""
import re

TYPES = ["kinetic-text", "iso-explainer", "data-story", "photo-promo", "walkthrough", "ai-glow", "minimal-scene"]
MIN_S, MAX_S = 2.0, 4.0


def validate(C):
    """Raise SystemExit with a plain message on the first problem. Called when the project loads."""
    ins = C.get("inserts") or []
    seen = set()
    for x in ins:
        i = x.get("id", "?")
        if not re.fullmatch(r"i\d+", str(i)):
            raise SystemExit(f"insert id {i!r}: use i1, i2, ...")
        if i in seen or i in {s["id"] for s in C.get("scenes", [])}:
            raise SystemExit(f"insert id {i!r} is used twice")
        seen.add(i)
        if x.get("type") not in TYPES:
            raise SystemExit(f"insert {i}: type {x.get('type')!r} is not one of: {', '.join(TYPES)}")
        s = x.get("seconds")
        if not isinstance(s, (int, float)) or not (MIN_S <= s <= MAX_S):
            raise SystemExit(f"insert {i}: seconds must be {MIN_S:g} to {MAX_S:g} (a cutaway), got {s!r}")
        if not isinstance(x.get("start"), dict) or "line" not in x["start"]:
            raise SystemExit(f"insert {i}: start must be a trigger {{line, word, nth, offset}}")
        CHECK[x["type"]](i, x, C)


def _txt(i, x, key, mx, req=True):
    v = x.get(key)
    if v is None and not req:
        return
    if not isinstance(v, str) or not v.strip():
        raise SystemExit(f"insert {i} ({x['type']}): '{key}' is required text")
    if len(v) > mx:
        raise SystemExit(f"insert {i}: '{key}' is {len(v)} characters; the most that fits is {mx}")


def _list(i, x, key, lo, hi, mx):
    v = x.get(key)
    if not isinstance(v, list) or not (lo <= len(v) <= hi):
        raise SystemExit(f"insert {i} ({x['type']}): '{key}' must be a list of {lo} to {hi} items")
    for it in v:
        t = it if isinstance(it, str) else (it or {}).get("label")
        if not isinstance(t, str) or not t.strip() or len(t) > mx:
            raise SystemExit(f"insert {i}: every '{key}' item needs text of 1 to {mx} characters, got {it!r}")


def _check_kinetic(i, x, C): _list(i, x, "words", 2, 8, 14)
def _check_iso(i, x, C): _list(i, x, "steps", 3, 3, 16)
def _check_walk(i, x, C): _list(i, x, "steps", 3, 4, 30); _txt(i, x, "title", 30, req=False)
def _check_glow(i, x, C): _txt(i, x, "text", 24); _txt(i, x, "sub", 40, req=False)
def _check_minimal(i, x, C): _txt(i, x, "text", 60); _txt(i, x, "kicker", 24, req=False)


def _check_data(i, x, C):
    if not isinstance(x.get("number"), (int, float)) or isinstance(x.get("number"), bool):
        raise SystemExit(f"insert {i} (data-story): 'number' must be a number the owner supplied")
    _txt(i, x, "label", 40)
    _txt(i, x, "source", 60)   # where the number comes from; shown small on screen. Never invented.
    for k in ("prefix", "suffix"):
        _txt(i, x, k, 6, req=False)
    bars = x.get("bars") or []
    if len(bars) > 4:
        raise SystemExit(f"insert {i}: at most 4 bars")
    for b in bars:
        if not isinstance(b.get("label"), str) or len(b["label"]) > 16 or not isinstance(b.get("value"), (int, float)) or not 0 <= b["value"] <= 100:
            raise SystemExit(f"insert {i}: a bar needs a label (16 characters at most) and a value 0 to 100, got {b!r}")


def _check_photo(i, x, C):
    _txt(i, x, "title", 32); _txt(i, x, "image", 80)
    p = C["paths"]["assets"] / "images" / x["image"]
    if not p.exists():
        raise SystemExit(f"insert {i} (photo-promo): {p.relative_to(C['paths']['root'])} does not exist. Upload the photo to the inbox "
                         f"(it is copied to assets/<name>/images/). I never generate or fetch images.")


CHECK = {"kinetic-text": _check_kinetic, "iso-explainer": _check_iso, "data-story": _check_data, "photo-promo": _check_photo,
         "walkthrough": _check_walk, "ai-glow": _check_glow, "minimal-scene": _check_minimal}

ESC = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
LABEL = lambda it: it if isinstance(it, str) else it["label"]

# ------------------------------------------------------------------ shared pieces
BASE_CSS = """
.bg { position: absolute; inset: 0; }
.ic { position: absolute; }
.t { font-family: 'Inter', sans-serif; letter-spacing: -0.02em; }
"""


def _wrap(P, body):
    """Full-screen layer: opaque background plus content. `@@-all` fades in and out at the edges of the window."""
    return (f'    <div id="@@-all" style="position:absolute;inset:0">'
            f'<div class="bg" style="background:radial-gradient(120% 80% at 50% 38%, {P["bg2"]} 0%, {P["bg"]} 70%)"></div>\n{body}\n    </div>')


def _frame(js, dur):
    return (f'      gsap.set("#@@-all", {{ opacity: 0 }});\n      tl.to("#@@-all", {{ opacity: 1, duration: 0.1, ease: "power1.out" }}, 0);\n{js}\n'
            f'      tl.to("#@@-all", {{ opacity: 0, duration: 0.14, ease: "power1.in" }}, {round(dur - 0.14, 3)});')


def kinetic_text(x, P, D):
    ws = x["words"]; n = len(ws); mx = max(len(w) for w in ws)
    size = min(150, int(824 / (mx * 0.62)), int(560 / (n * 1.12)))
    lh = round(size * 1.1)
    top = round(630 - n * lh / 2)
    step = (D - 0.75) / n
    html, js, sf = [], [], []
    for k, w in enumerate(ws):
        col = P["accent"] if k == n - 1 else P["ink"]
        wt = 901 if k == n - 1 else 900          # 901 = the emphasised word: stays bold in the light looks (see skin())
        html.append(f'      <div class="ic t" id="@@-w{k}" style="left:64px;width:fit-content;max-width:824px;top:{top + k * lh}px;height:{lh}px;line-height:{lh}px;font-size:{size}px;font-weight:{wt};'
                    f'text-align:left;white-space:nowrap;color:{col}">{ESC(w)}</div>')
        t = round(0.18 + k * step, 2)
        js.append(f'      gsap.set("#@@-w{k}", {{ opacity: 0, y: 40, scale: 0.8, transformOrigin: "0% 50%" }});')
        js.append(f'      tl.to("#@@-w{k}", {{ opacity: 1, y: 0, scale: 1, duration: 0.32, ease: "expo.out" }}, {t});')
        sf.append((t, "tick", f"word {k + 1}"))
    return _wrap(P, "\n".join(html)), _frame("\n".join(js), D), "", sf


def iso_explainer(x, P, D):
    st = [LABEL(s) for s in x["steps"]]
    T, CX = 34, 330
    html, js, sf = [], [], []
    for k, lab in enumerate(st):
        y = 340 + k * 190; last = k == len(st) - 1
        top = P["accent"] if last else "#1E222D"; left = "#141720"; right = "#0C0E14"
        svg = (f'<svg width="360" height="{180 + T}" viewBox="0 0 360 {180 + T}">'
               f'<polygon points="0,90 180,180 180,{180 + T} 0,{90 + T}" fill="{left}" stroke="rgba(255,255,255,0.14)" stroke-width="2"/>'
               f'<polygon points="360,90 180,180 180,{180 + T} 360,{90 + T}" fill="{right}" stroke="rgba(255,255,255,0.14)" stroke-width="2"/>'
               f'<polygon points="180,0 360,90 180,180 0,90" fill="{top}" stroke="rgba(255,255,255,0.3)" stroke-width="2"/></svg>')
        num = f'<div class="ic t" id="@@-n{k}" style="left:{CX - 24}px;top:{y + 66}px;width:48px;height:48px;line-height:48px;text-align:center;font-size:36px;font-weight:900;color:{P["bg"] if last else P["accent"]}">{k + 1}</div>'
        html.append(f'      <div class="ic" id="@@-s{k}" style="left:{CX - 180}px;top:{y}px;width:360px;height:{180 + T}px">{svg}</div>\n      {num}')
        html.append(f'      <div class="ic t" id="@@-l{k}" style="left:560px;top:{y + 56}px;width:328px;height:70px;line-height:70px;font-size:36px;font-weight:700;white-space:nowrap;color:{P["ink"]}">{ESC(lab)}</div>')
        t = round(0.2 + k * (D - 1.0) / len(st), 2)
        js.append(f'      gsap.set(["#@@-s{k}", "#@@-n{k}"], {{ opacity: 0, y: -40 }}); gsap.set("#@@-l{k}", {{ opacity: 0, x: -24 }});')
        js.append(f'      tl.to(["#@@-s{k}", "#@@-n{k}"], {{ opacity: 1, y: 0, duration: 0.5, ease: "back.out(1.5)" }}, {t});')
        js.append(f'      tl.to("#@@-l{k}", {{ opacity: 1, x: 0, duration: 0.4, ease: "power3.out" }}, {round(t + 0.18, 2)});')
        sf.append((t + 0.12, "pop" if k == 0 else "tick", f"step {k + 1}"))
    return _wrap(P, "\n".join(html)), _frame("\n".join(js), D), "", sf


def data_story(x, P, D):
    n = x["number"]; dec = x.get("decimals", 0 if float(n).is_integer() else 1)
    pre, suf = x.get("prefix", ""), x.get("suffix", "")
    bars = x.get("bars") or []
    big = f'{pre}{n:.{dec}f}{suf}'
    size = min(230, int(824 / (len(big) * 0.64)))
    html = [f'      <div class="ic t" id="@@-lab" style="left:64px;top:330px;width:824px;height:44px;line-height:44px;font-size:34px;font-weight:700;color:{P["mute"]};white-space:nowrap">{ESC(x["label"])}</div>',
            f'      <div class="ic t" id="@@-num" style="left:64px;top:390px;width:824px;height:{round(size * 1.05)}px;line-height:{round(size * 1.05)}px;font-size:{size}px;font-weight:900;color:{P["accent"]};white-space:nowrap">{ESC(pre)}0{ESC(suf)}</div>']
    y0 = 390 + round(size * 1.05) + 40
    js = ['      gsap.set(["#@@-lab", "#@@-num"], { opacity: 0, y: 30 });',
          '      tl.to("#@@-lab", { opacity: 1, y: 0, duration: 0.4, ease: "power3.out" }, 0.15);',
          '      tl.to("#@@-num", { opacity: 1, y: 0, duration: 0.4, ease: "power3.out" }, 0.25);',
          f'      const o = {{ v: 0 }}; tl.to(o, {{ v: {n}, duration: {round(min(1.4, D - 1.2), 2)}, ease: "power2.out", onUpdate() {{ SEL("#@@-num").textContent = {pre!r} + o.v.toFixed({dec}) + {suf!r}; }} }}, 0.35);']
    sf = [(0.2, "pop", "number"), (round(0.35 + min(1.4, D - 1.2), 2), "ding", "number settles")]
    for k, b in enumerate(bars):
        y = y0 + k * 70
        html.append(f'      <div class="ic t" id="@@-bl{k}" style="left:64px;top:{y}px;width:210px;height:52px;line-height:52px;font-size:28px;font-weight:600;color:{P["ink"]};white-space:nowrap">{ESC(b["label"])}</div>')
        html.append(f'      <div class="ic" id="@@-bt{k}" style="left:290px;top:{y + 8}px;width:598px;height:36px;border-radius:18px;background:rgba(255,255,255,0.1)"></div>')
        html.append(f'      <div class="ic" id="@@-bf{k}" style="left:290px;top:{y + 8}px;width:598px;height:36px;border-radius:18px;background:{P["accent"] if k == 0 else P["hi"]};transform-origin:0% 50%"></div>')
        js.append(f'      gsap.set(["#@@-bl{k}", "#@@-bt{k}"], {{ opacity: 0 }}); gsap.set("#@@-bf{k}", {{ scaleX: 0 }});')
        js.append(f'      tl.to(["#@@-bl{k}", "#@@-bt{k}"], {{ opacity: 1, duration: 0.25 }}, {round(0.7 + k * 0.15, 2)});')
        js.append(f'      tl.to("#@@-bf{k}", {{ scaleX: {b["value"] / 100}, duration: 0.7, ease: "power3.out" }}, {round(0.8 + k * 0.15, 2)});')
        sf.append((round(0.8 + k * 0.15, 2), "tick", f"bar {k + 1}"))
    html.append(f'      <div class="ic t" id="@@-src" style="left:64px;top:900px;width:824px;height:40px;line-height:40px;font-size:26px;font-weight:500;color:{P["mute"]};white-space:nowrap">Source: {ESC(x["source"])}</div>')
    js.append('      gsap.set("#@@-src", { opacity: 0 }); tl.to("#@@-src", { opacity: 1, duration: 0.3 }, 0.9);')
    return _wrap(P, "\n".join(html)), _frame("\n".join(js), D), "", sf


def photo_promo(x, P, D):
    html = [f'      <div class="ic" id="@@-ph" style="left:64px;top:300px;width:824px;height:540px;border-radius:44px;overflow:hidden;background:#11131A;border:1px solid rgba(255,255,255,0.09)">'
            f'<img id="@@-img" src="assets/images/{ESC(x["image"])}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transform-origin:50% 50%"/></div>',
            f'      <div class="ic t" id="@@-title" style="left:64px;top:860px;width:824px;height:72px;line-height:72px;font-size:46px;font-weight:800;color:{P["ink"]};white-space:nowrap;overflow:hidden;text-overflow:clip">{ESC(x["title"])}</div>']
    js = ['      gsap.set("#@@-ph", { opacity: 0, scale: 0.94 }); gsap.set("#@@-title", { opacity: 0, y: 24 });',
          '      tl.to("#@@-ph", { opacity: 1, scale: 1, duration: 0.5, ease: "expo.out" }, 0.1);',
          f'      tl.fromTo("#@@-img", {{ scale: 1.0 }}, {{ scale: 1.12, duration: {D}, ease: "none" }}, 0);',
          '      tl.to("#@@-title", { opacity: 1, y: 0, duration: 0.4, ease: "power3.out" }, 0.45);']
    return _wrap(P, "\n".join(html)), _frame("\n".join(js), D), "", [(0.12, "pop", "photo"), (0.5, "tick", "title")]


def walkthrough(x, P, D):
    st = [LABEL(s) for s in x["steps"]]; n = len(st); title = x.get("title", "")
    rh = 120; top0 = 400 if title else 360
    html = [f'      <div class="ic" id="@@-card" style="left:64px;top:{top0 - 40}px;width:824px;height:{n * rh + 80}px;border-radius:44px;background:#0B0D13;border:1px solid rgba(255,255,255,0.09)"></div>']
    if title:
        html.append(f'      <div class="ic t" id="@@-ttl" style="left:64px;top:310px;width:824px;height:56px;line-height:56px;font-size:36px;font-weight:700;color:{P["mute"]};white-space:nowrap">{ESC(title)}</div>')
    js = ['      gsap.set("#@@-card", { opacity: 0, scale: 0.96 }); tl.to("#@@-card", { opacity: 1, scale: 1, duration: 0.4, ease: "expo.out" }, 0.1);']
    if title:
        js.append('      gsap.set("#@@-ttl", { opacity: 0 }); tl.to("#@@-ttl", { opacity: 1, duration: 0.3 }, 0.15);')
    sf = [(0.12, "pop", "card")]
    span = D - 1.0
    for k, lab in enumerate(st):
        y = top0 + k * rh
        html.append(f'      <div class="ic" id="@@-r{k}" style="left:96px;top:{y}px;width:760px;height:{rh - 16}px;border-radius:{(rh - 16) // 2}px;background:#161922"></div>')
        html.append(f'      <div class="ic" id="@@-d{k}" style="left:120px;top:{y + 20}px;width:56px;height:56px;border-radius:50%;border:3px solid rgba(255,255,255,0.38);display:flex;align-items:center;justify-content:center">'
                    f'<svg id="@@-c{k}" width="30" height="30" viewBox="0 0 26 26" fill="none"><path d="M5 14l5 5 11-12" stroke="{P["bg"]}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg></div>')
        html.append(f'      <div class="ic t" id="@@-x{k}" style="left:200px;top:{y}px;width:640px;height:{rh - 16}px;line-height:{rh - 16}px;font-size:34px;font-weight:600;color:{P["ink"]};white-space:nowrap">{ESC(lab)}</div>')
        t = round(0.6 + k * span / n, 2)
        js.append(f'      gsap.set("#@@-c{k}", {{ opacity: 0, scale: 0.4 }});')
        js.append(f'      tl.to("#@@-d{k}", {{ backgroundColor: "{P["accent"]}", borderColor: "{P["accent"]}", duration: 0.15 }}, {t});')
        js.append(f'      tl.to("#@@-c{k}", {{ opacity: 1, scale: 1, duration: 0.25, ease: "back.out(2)" }}, {t});')
        js.append(f'      tl.to("#@@-r{k}", {{ backgroundColor: "#232735", duration: 0.15 }}, {t}); tl.to("#@@-r{k}", {{ backgroundColor: "#161922", duration: 0.4 }}, {round(t + 0.45, 2)});')
        sf.append((t, "tick" if k < n - 1 else "ding", f"step {k + 1}"))
    # cursor travels to each row's dot just before it ticks
    cur = f'<svg width="46" height="52" viewBox="0 0 46 52"><path d="M6 4l32 22-14 3 8 17-7 3-8-17-11 10z" fill="#FFFFFF" stroke="{P["bg"]}" stroke-width="3" stroke-linejoin="round"/></svg>'
    html.append(f'      <div class="ic" id="@@-cur" style="left:0;top:0;width:46px;height:52px">{cur}</div>')
    js.append(f'      gsap.set("#@@-cur", {{ opacity: 0, x: 700, y: {top0 + 60} }}); tl.to("#@@-cur", {{ opacity: 1, duration: 0.2 }}, 0.35);')
    for k in range(n):
        t = round(0.6 + k * span / n, 2)
        js.append(f'      tl.to("#@@-cur", {{ x: 150, y: {top0 + k * rh + 34}, duration: 0.4, ease: "power3.inOut" }}, {round(t - 0.42, 2)});')
        js.append(f'      tl.to("#@@-cur", {{ scale: 0.86, duration: 0.07 }}, {round(t - 0.04, 2)}); tl.to("#@@-cur", {{ scale: 1, duration: 0.2, ease: "back.out(2)" }}, {round(t + 0.03, 2)});')
    js.append(f'      tl.to("#@@-cur", {{ opacity: 0, duration: 0.2 }}, {round(D - 0.5, 2)});')
    return _wrap(P, "\n".join(html)), _frame("\n".join(js), D), "", sf


def ai_glow(x, P, D):
    sub = x.get("sub", "")
    html = [f'      <div id="@@-halo" style="position:absolute;left:{476 - 520}px;top:{630 - 520}px;width:1040px;height:1040px;border-radius:50%;background:radial-gradient(circle, {P["accent"]}66 0%, {P["accent"]}22 38%, transparent 68%)"></div>',
            f'      <div class="ic" id="@@-orb" style="left:{476 - 240}px;top:{630 - 240}px;width:480px;height:480px;border-radius:50%;background:radial-gradient(circle at 38% 32%, {P["hi"]} 0%, {P["accent"]} 42%, #3A2200 100%);box-shadow:0 0 90px {P["accent"]}88"></div>']
    for k in range(3):
        html.append(f'      <div class="ic" id="@@-ring{k}" style="left:{476 - 240}px;top:{630 - 240}px;width:480px;height:480px;border-radius:50%;border:3px solid {P["accent"]};opacity:0"></div>')
    html.append(f'      <div class="ic t" id="@@-tx" style="left:{476 - 300}px;top:{630 - 70}px;width:600px;height:90px;line-height:90px;text-align:center;font-size:{min(76, int(560 / (len(x["text"]) * 0.58)))}px;font-weight:900;color:{P["bg"]};white-space:nowrap">{ESC(x["text"])}</div>')
    if sub:
        html.append(f'      <div class="ic t" id="@@-sub" style="left:64px;top:880px;width:824px;height:48px;line-height:48px;text-align:center;font-size:32px;font-weight:600;color:{P["ink"]};white-space:nowrap">{ESC(sub)}</div>')
    js = ['      gsap.set("#@@-orb", { scale: 0.6, opacity: 0 }); gsap.set("#@@-halo", { opacity: 0 }); gsap.set("#@@-tx", { opacity: 0, scale: 0.9 });',
          '      tl.to("#@@-orb", { scale: 1, opacity: 1, duration: 0.55, ease: "back.out(1.4)" }, 0.1);',
          '      tl.to("#@@-halo", { opacity: 1, duration: 0.6 }, 0.1);',
          f'      tl.to("#@@-orb", {{ scale: 1.05, duration: 0.9, ease: "sine.inOut", repeat: {max(1, int(D / 0.9))}, yoyo: true }}, 0.7);',
          '      tl.to("#@@-tx", { opacity: 1, scale: 1, duration: 0.4, ease: "power3.out" }, 0.4);']
    for k in range(3):
        t = round(0.35 + k * 0.5, 2)
        js.append(f'      gsap.set("#@@-ring{k}", {{ opacity: 0, scale: 1 }});')
        js.append(f'      tl.fromTo("#@@-ring{k}", {{ opacity: 0.8, scale: 1 }}, {{ opacity: 0, scale: 1.3, duration: 1.1, ease: "power2.out" }}, {t});')
    if sub:
        js.append('      gsap.set("#@@-sub", { opacity: 0, y: 20 }); tl.to("#@@-sub", { opacity: 1, y: 0, duration: 0.4 }, 0.8);')
    return _wrap(P, "\n".join(html)), _frame("\n".join(js), D), "", [(0.15, "pop", "orb"), (0.45, "chime", "glow")]


def minimal_scene(x, P, D):
    words = x["text"].split(); size = 84
    per = max(8, int(824 / (size * 0.56)))           # characters per line
    lines, cur = [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > per:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    if len(lines) > 3 or any(len(l) > per for l in lines):
        raise SystemExit(f"minimal-scene: '{x['text']}' does not fit in 3 lines at {size}px; shorten it")
    lh = 104; top = round(630 - len(lines) * lh / 2)
    html = [f'      <div class="ic" id="@@-bar" style="left:64px;top:{top - 36}px;width:120px;height:8px;border-radius:4px;background:{P["accent"]};transform-origin:0% 50%"></div>']
    js = ['      gsap.set("#@@-bar", { scaleX: 0 }); tl.to("#@@-bar", { scaleX: 1, duration: 0.45, ease: "expo.out" }, 0.1);']
    if x.get("kicker"):
        html.append(f'      <div class="ic t" id="@@-k" style="left:64px;top:{top - 100}px;width:824px;height:48px;line-height:48px;font-size:30px;font-weight:700;letter-spacing:0.08em;color:{P["mute"]};white-space:nowrap">{ESC(x["kicker"].upper())}</div>')
        js.append('      gsap.set("#@@-k", { opacity: 0 }); tl.to("#@@-k", { opacity: 1, duration: 0.3 }, 0.25);')
    for k, l in enumerate(lines):
        html.append(f'      <div class="ic t" id="@@-ln{k}" style="left:64px;top:{top + k * lh}px;width:824px;height:{lh}px;line-height:{lh}px;font-size:{size}px;font-weight:800;color:{P["ink"]};white-space:nowrap">{ESC(l)}</div>')
        js.append(f'      gsap.set("#@@-ln{k}", {{ opacity: 0, y: 26 }}); tl.to("#@@-ln{k}", {{ opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }}, {round(0.3 + k * 0.22, 2)});')
    return _wrap(P, "\n".join(html)), _frame("\n".join(js), D), "", [(0.12, "pop", "bar")]


BUILD = {"kinetic-text": kinetic_text, "iso-explainer": iso_explainer, "data-story": data_story, "photo-promo": photo_promo,
         "walkthrough": walkthrough, "ai-glow": ai_glow, "minimal-scene": minimal_scene}


def palette(C):
    """Colours per look. Look D is the original palette. A, B and C are my adaptation of each look's colours to full-screen cutaways
    (the look specs cover panels and scenes, not inserts)."""
    c = C["colors"]; look = C.get("look", "D")
    d = dict(bg=c["capsule"], bg2="#141824", ink=c["text"], accent=c["accent"], hi=c["caption_highlight"], mute="rgba(255,255,255,0.66)")
    if look == "A":
        d.update(bg="#0A1424", bg2="#24426E", accent="#FFD27A", hi="#FFE3A8")
    elif look == "B":
        d.update(bg="#06080D", bg2="#17130C", accent="#E6C98F", hi="#F3E2BC")
    elif look == "C":
        d.update(bg="#050505", bg2="#121212", accent="#FFD27A", hi="#FFE3A8")
    return d


# Fixed greys used by the builders, remapped for the other looks (A glass, B smoked champagne, C no panels).
SKIN = {
    "A": {"#1E222D": "rgba(255,255,255,0.22)", "#141720": "rgba(255,255,255,0.12)", "#0C0E14": "rgba(255,255,255,0.08)", "#0B0D13": "rgba(255,255,255,0.14)",
          "#161922": "rgba(255,255,255,0.16)", "#232735": "rgba(255,255,255,0.28)", "#11131A": "rgba(255,255,255,0.14)", "rgba(255,255,255,0.09)": "rgba(255,255,255,0.4)"},
    "B": {"#1E222D": "#2A2418", "#141720": "#1B170F", "#0C0E14": "#120F09", "#0B0D13": "rgba(6,8,13,0.66)", "#161922": "rgba(230,201,143,0.08)",
          "#232735": "rgba(230,201,143,0.2)", "#11131A": "#0E0C08", "rgba(255,255,255,0.09)": "rgba(230,201,143,0.45)"},
    "C": {"#1E222D": "#1B1B1B", "#141720": "#101010", "#0C0E14": "#0A0A0A", "#232735": "rgba(255,255,255,0.14)", "#11131A": "#0E0E0E"},
}


def skin(body, js, look):
    """Remap fixed greys and, for B and C, use light type (300) with bold only on the emphasised word (weight 901 marks it)."""
    import re as _re
    if look == "D":
        return body.replace("font-weight:901", "font-weight:900"), js
    if look == "C":   # no boxes: the walkthrough card disappears and its rows become hairline rows
        body = body.replace("background:#0B0D13;border:1px solid rgba(255,255,255,0.09)", "background:transparent;border:0")
        body = body.replace("background:#161922", "background:transparent;border-radius:0;border-bottom:1px solid rgba(255,255,255,0.85)")
    for k, v in SKIN[look].items():
        body, js = body.replace(k, v), js.replace(k, v)
    if look in ("B", "C"):
        body = _re.sub(r"font-weight:(900|800)\b", "font-weight:300", body)
        body = _re.sub(r"font-weight:(700|600)\b", "font-weight:400", body)
        body = body.replace("font-weight:901", "font-weight:800")
    else:
        body = body.replace("font-weight:901", "font-weight:900")
    return body, js
