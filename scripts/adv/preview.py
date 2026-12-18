"""preview pack: `python3 scripts/build.py <project> preview-pack` prints one JSON file (< 300 KB) from which the Studio draws the resting frame of every scene type at any width and height.

How it is made (nothing is copied by hand):
  * graphics.py runs with ADV_PACK=1 once per look (A, B, D). The very same scene functions that lay out the video run on symbolic lengths (class E): every position, size,
    radius and font size comes out as a CSS calc() of var(--X) var(--Y) var(--W) var(--H), and every text is a {{token}} (the scene config key). Look C has its own layouts and is not free-size.
  * preview_rest.js loads the real scene in Chromium at its resting time and records what the animation left on each element (opacity, transform, colour, typed text, counters).
  * The pack holds, per scene type (and variant): the HTML per look, those resting overrides, the default rectangle and the min / max limits; plus one JS function, `draw`,
    that clamps width and height, fills in the texts and draws the frame in a shadow root. No network, no GSAP.
  * Logos and the reveal frame are never drawn: a logo is a plain circle labelled with its file name.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from . import cfgmod, looks

ROOT = cfgmod.ROOT
LOOKS = ("A", "B", "D")
DEFAULT_GSAP = "/root/.npm/_npx/12484af0ccde23df/node_modules/hyperframes/dist/vendor/npm/gsap@3.15.0/dist/gsap.min.js"

DRAW = r"""function drawScene(pack, host, o) {
  const t = pack.templates[o.key];
  if (!t) throw new Error("no template " + o.key);
  const look = o.look || pack.default_look;
  if (!t.body[look]) throw new Error("scene type " + o.key + " has no look " + look + " in this pack");
  const L = t.limits, num = (v, d) => (typeof v === "number" && isFinite(v) ? v : d);
  const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), Math.max(lo, hi));
  const w = clamp(num(o.width, t.default[2]), L.min_w, L.max_w), h = clamp(num(o.height, t.default[3]), L.min_h, L.max_h);
  const x = num(o.x, t.default[0]), y = num(o.y, t.default[1]);
  const texts = Object.assign({}, t.texts, o.texts || {}), pfx = o.prefix || t.prefix;
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const re = new RegExp("\\b" + t.prefix + "-", "g");
  let body = t.body[look];
  if (body[0] === "=") body = t.body[body.slice(1)];
  body = body.replace(re, pfx + "-");
  body = body.replace(/\{\{([^}]+)\}\}/g, (m, k) => {
    if (k !== "hl") return esc(texts[k] == null ? "" : texts[k]);
    const hd = esc(texts.headline || ""), hi = esc(texts.highlight || "");
    return hi ? hd.replace(hi, '<span style="color:' + pack.looks[look].accent + '">' + hi + "</span>") : hd;
  });
  const root = host.shadowRoot || host.attachShadow({ mode: "open" });
  root.innerHTML = "<style>" + t.style[look].map((h) => pack.styles[h]).join("\n") + "</style><div id=\"root\" style=\"--X:" + x + ";--Y:" + y + ";--W:" + w + ";--H:" + h + "\">" + body + "</div>";
  const rest = t.rest[look] === "D" ? t.rest.D : t.rest[look];
  for (const k in rest) {
    const parts = k.split(" svg"), host2 = root.getElementById(pfx + "-" + parts[0]);
    const el = host2 && (parts.length > 1 ? host2.querySelector(":scope > svg") : host2);
    if (!el) continue;
    const r = rest[k];
    if (r.s) for (const p in r.s) el.style.setProperty(p, r.s[p]);
    if (r.t != null) el.textContent = r.t.replace(/\{\{([^}]+)\}\}/g, (m, kk) => (texts[kk] == null ? "" : texts[kk]));
  }
  root.querySelectorAll("[data-rest-tx]").forEach((el) => { el.style.transform = "translate(" + el.getAttribute("data-rest-tx") + ", 0px)"; });   // travel that depends on the width (the playhead)
  return { x: x, y: y, width: w, height: h, clamped: w !== o.width && o.width != null || h !== o.height && o.height != null };
}"""

EXTRA_CSS = (".plogo{width:72px;height:72px;border-radius:50%;background:#D5D9E0;color:#222;font:600 11px 'Inter',sans-serif;display:flex;align-items:center;justify-content:center;"
             "text-align:center;word-break:break-all;padding:6px;line-height:1.1}"
             ".pimg{position:absolute;inset:0;background:#3a4252;color:#cfd6e4;font:600 20px 'Inter',sans-serif;display:flex;align-items:center;justify-content:center;text-align:center;padding:12px}")


def _run_graphics(project, look, scratch):
    env = dict(os.environ, ADV_PACK="1", ADV_LOOK=look, ADV_SCRATCH=str(scratch))
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "adv" / "graphics.py"), project], cwd=ROOT, env=env, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"preview pack: graphics.py failed for {project} look {look}:\n{(r.stderr or r.stdout)[-600:]}")
    d = Path(scratch) / project
    return json.loads((d / "timing" / "pack-raw.json").read_text()), json.loads((d / "timing" / "sfx.json").read_text()), d / "graphics"


def _rest(gdir, shots):
    gs = os.environ.get("GSAP_JS") or next((str(x) for x in [Path(DEFAULT_GSAP)] + sorted(Path.home().glob(".npm/_npx/*/node_modules/hyperframes/dist/vendor/npm/gsap@*/dist/gsap.min.js")) if x.exists()), DEFAULT_GSAP)
    for attempt in (1, 2):             # headless Chromium sometimes fails to start: one retry
        try:
            r = subprocess.run(["node", str(ROOT / "scripts" / "adv" / "preview_rest.js"), str(gdir), gs, json.dumps(shots)], capture_output=True, text=True, cwd=ROOT, timeout=180)
            break
        except subprocess.TimeoutExpired:
            if attempt == 2:
                raise SystemExit("preview pack: preview_rest.js timed out twice")
    if r.returncode:
        raise SystemExit("preview pack: preview_rest.js failed:\n" + (r.stderr or r.stdout)[-600:])
    return json.loads(r.stdout)


def _key(t, variant):
    return f"{t}:{variant}" if variant else t


def _tidy(html):
    return re.sub(r">\s+<", "><", html).strip()


def _rules(css, table):
    """css -> list of rule hashes (each rule stored once in `table`, shared by all scene types)."""
    parts = re.findall(r"[^{}]*\{[^{}]*\}", css)
    assert "".join(parts).replace("\n", "").replace(" ", "") == css.replace("\n", "").replace(" ", ""), "css with nested braces"
    out = []
    for r in parts:
        r = r.strip()
        h = hashlib.sha1(r.encode()).hexdigest()[:6]
        table[h] = r
        out.append(h)
    return out


def _swap_media(body):
    body = re.sub(r'<img src="assets/logos/(\{\{[^}]+\}\})"[^>]*/?>', r'<div class="plogo">\1</div>', body)
    body = re.sub(r'<img src="assets/images/([^"]+)"[^>]*/?>', r'<div class="pimg">\1</div>', body)
    assert "<img" not in body, "an image was left in the pack: logos and frames are never drawn"
    return body


def build(project):
    C = cfgmod.load(project)
    projs = [p.parent.name for p in sorted((ROOT / "projects").glob("*/project.json")) if not p.parent.name.startswith("_")]
    if project in projs:
        projs.remove(project)
    projs = [project] + projs                                   # this project's own scenes come first
    tmpd = Path(tempfile.mkdtemp(prefix="adv-pack-"))
    templates, styles, mine, notes = {}, {}, [], {}
    cfgs = {pn: json.loads((ROOT / "projects" / pn / "project.json").read_text()) for pn in projs}
    for pn in projs:
        for look in LOOKS:
            raw, sfx, gdir = _run_graphics(pn, look, tmpd / look)
            win = sfx["windows"]
            shots = [[sid, round(win[sid][1] - win[sid][0] - 0.6, 3)] for sid, v in raw.items() if "body" in v and sid in win]
            rest = _rest(gdir, shots) if shots else {}
            for sc in cfgs[pn]["scenes"]:
                sid = sc["id"]; v = raw.get(sid)
                if v is None:
                    continue
                key = _key(v["type"], v["variant"])
                if "skipped" in v:
                    notes[f"{key}:{look}"] = v["skipped"]
                    continue
                t = templates.setdefault(key, dict(type=v["type"], variant=v["variant"], from_scene=f"{pn}:{sid}", prefix=sid, default=v["default"], limits=v["limits"],
                                                   texts={}, body={}, style={}, rest={}))
                if t["from_scene"] == f"{pn}:{sid}":
                    t["texts"] = v["texts"]
                    t["style"][look] = _rules(v["css"] + "\n" + EXTRA_CSS, styles)
                    t["body"][look] = _tidy(_swap_media(v["body"]))
                    # rest: ids without the scene prefix, text turned back into {{tokens}} where it equals a config text
                    rv = {}
                    inv = sorted(((val, "{{" + pth + "}}") for pth, val in v["texts"].items()), key=lambda a: -len(a[0]))
                    for eid, o in rest.get(sid, {}).items():
                        o = dict(o)
                        if "t" in o:
                            o["t"] = next((tok for val, tok in inv if val == o["t"]), o["t"])
                        rv[eid[len(sid) + 1:]] = o
                    t["rest"][look] = rv
                if pn == project and look == "D":
                    mine.append(dict(id=sid, line=sc["start"]["line"], key=key, texts=v["texts"], default=v["default"],
                                     request={k: sc[k] for k in ("width", "height", "offset", "scale", "scale_x", "scale_y") if k in sc}))
    # a body or resting state identical to another look's is stored once ("=D")
    for t in templates.values():
        for lk in ("B", "A"):
            if lk in t["body"] and t["body"][lk] == t["body"].get("D"):
                t["body"][lk] = "=D"
        if t["body"].get("B") == t["body"].get("A") and t["body"].get("B", "=").startswith("<"):
            t["body"]["B"] = "=A"
        for lk in LOOKS:
            if lk != "D" and lk in t["rest"] and t["rest"][lk] == t["rest"].get("D"):
                t["rest"][lk] = "D"
    fonts = {}
    for t in templates.values():
        for lk in t["body"]:
            for fam in {"Inter"}:
                ws = set(re.findall(r"font-weight:\s*(\d{3})", (t["body"][lk] if t["body"][lk][0] != "=" else t["body"][t["body"][lk][1:]]) + "".join(styles[h] for h in t["style"][lk])))
                fonts.setdefault(fam, set()).update(ws | {"400"})
    fl = [dict(family=f, weights=sorted(int(w) for w in ws), used_for="all scene text",
               note="load these before calling draw (the pack does not embed font files)") for f, ws in fonts.items()]
    pack = {"preview_pack": 1,
            "engine": {"commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()},
            "stage": {"width": 1080, "height": 1920, "note": "positions and sizes are output pixels; draw() puts the scene at x, y inside a 1080x1920 host"},
            "default_look": C.get("look", "D"),
            "looks": {lk: {"accent": looks.accent(C, lk)} for lk in LOOKS},
            "look_c": "not free-size: Look C has its own editorial layouts, so no template is exported for it",
            "fonts": fl,
            "logos": "never drawn: a logo is a plain circle (class plogo) labelled with its file name; the reveal frame is a plain box (class pimg) labelled with its file name",
            "usage": "const drawScene = new Function('return ' + pack.draw)(); drawScene(pack, hostElement, {key, look, width, height, x, y, texts, prefix})  // host: a 1080x1920 box; key = 'type' or 'type:variant'; texts: {path: string} (default: the template's own sample texts)",
            "draw": DRAW,
            "styles": styles, "templates": templates, "scenes": mine}
    if notes:
        pack["skipped"] = notes
    pack["_tmp"] = str(tmpd)          # removed before printing (the test reads the engine's own scene files from here)
    return pack


def run(project):
    pack = build(project)
    pack.pop("_tmp", None)
    print(json.dumps(pack, separators=(",", ":"), ensure_ascii=False))


def test(project):
    """The pack's drawing of each scene of the project at its default size, next to the engine's real still (same flat background, same resting time).
    Writes output/<project>/preview-test/<scene>.png (engine | pack | difference). Differences are allowed only inside logo discs and the reveal frame (never redrawn)."""
    import numpy as np
    from PIL import Image
    C = cfgmod.load(project)
    pack = build(project)
    tmpd = Path(pack.pop("_tmp"))
    look = C.get("look", "D")
    out = ROOT / "output" / project / "preview-test"
    out.mkdir(parents=True, exist_ok=True)
    pk = tmpd / "pack.json"
    pk.write_text(json.dumps(pack))
    sfx = json.loads((tmpd / look / project / "timing" / "sfx.json").read_text())
    win = sfx["windows"]
    sids = [m["id"] for m in pack["scenes"]]
    shots = [[sid, round(win[sid][1] - win[sid][0] - 0.6, 3)] for sid in sids]
    gs = os.environ.get("GSAP_JS") or DEFAULT_GSAP
    subprocess.run(["node", str(ROOT / "scripts/adv/preview_rest.js"), str(tmpd / look / project / "graphics"), gs, json.dumps(shots), str(tmpd / "engine")], check=True, capture_output=True, cwd=ROOT)
    jobs = [[m["id"], m["key"], look, None, None, None, None, m["id"]] for m in pack["scenes"]]
    r = subprocess.run(["node", str(ROOT / "scripts/adv/preview_draw.js"), str(pk), str(tmpd / "pack"), json.dumps(jobs)], check=True, capture_output=True, text=True, cwd=ROOT)
    boxes = json.loads(r.stdout)
    ok = True
    print(f"preview pack test, project {project}, look {look}: the pack's drawing at default size vs the engine's still")
    for m in pack["scenes"]:
        sid = m["id"]
        a = np.asarray(Image.open(tmpd / "engine" / f"{sid}.png").convert("RGB")).astype(int)
        b = np.asarray(Image.open(tmpd / "pack" / f"{sid}.png").convert("RGB")).astype(int)
        diff = np.abs(a - b).max(2)
        mask = np.zeros(diff.shape, bool)
        for x0, y0, x1, y1 in boxes[sid]["media"]:
            mask[max(0, int(y0) - 3):int(y1) + 3, max(0, int(x0) - 3):int(x1) + 3] = True
        outside = int(((diff > 8) & ~mask).sum()); inside = int(((diff > 8) & mask).sum())
        ys, xs = np.where((diff > 8) & ~mask)
        bb = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
        y0, y1 = max(0, int(m["default"][1]) - 20), min(1920, int(m["default"][1] + m["default"][3]) + 20)
        cmp_ = np.zeros((y1 - y0, 1080 * 3, 3), np.uint8)
        cmp_[:, :1080] = a[y0:y1]; cmp_[:, 1080:2160] = b[y0:y1]
        cmp_[:, 2160:] = np.stack([np.clip(diff[y0:y1] * 4, 0, 255)] * 3, -1)
        Image.fromarray(cmp_).save(out / f"{sid}.png")
        good = outside <= 12            # a few edge pixels: sub-pixel rounding of calc() against the engine's rounded numbers
        ok &= good
        print(f"  {sid} {m['key']:<28} changed pixels outside logos/frame: {outside:>5}  inside logos/frame: {inside:>5}  {'PASS' if good else 'FAIL ' + str(bb)}")
    print(f"  images: output/{project}/preview-test/<scene>.png (engine | pack | difference x4)")
    return 0 if ok else 1
