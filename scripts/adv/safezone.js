#!/usr/bin/env node
// Numeric safe-zone and face-zone check for a project's generated graphics and captions (`scripts/build.py <project> safezone`, also run by `report`).
//   node scripts/adv/safezone.js <project> [gsap.min.js]  -> prints each graphic's bounding box (union over the whole scene, including
//   float, entrances, exits, dragged chips, cursors) against project.json safe_zone, then checks over time (every 40 ms of each scene, every frame of each caption):
//     - every visible graphic and caption pill against the face zone (output/<p>/timing/face.json, from scripts/adv/face.py); scenes with hides_avatar true are exempt;
//     - caption pills inside the safe box when safe_zone.includes_captions is true (one box for captions and graphics);
//     - a graphic never overlaps a visible caption pill.
//   Exit code 1 on any problem.
// It loads each scene template in headless Chromium with the vendored GSAP and seeks the paused timeline every 40 ms.
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "../..");
const PROJECT = process.argv[2];
const CFG = JSON.parse(fs.readFileSync(path.join(ROOT, "projects", PROJECT, "project.json"), "utf8"));
const V3 = path.join(ROOT, ".build", PROJECT, "graphics");
const GSAP = process.argv[3] || process.env.GSAP_JS || "/root/.npm/_npx/12484af0ccde23df/node_modules/hyperframes/dist/vendor/npm/gsap@3.15.0/dist/gsap.min.js";
const BOX = { x0: CFG.safe_zone.x0, x1: CFG.safe_zone.x1, y0: CFG.safe_zone.y0, y1: CFG.safe_zone.y1 };
const TIMING = path.join(ROOT, "output", PROJECT, "timing");
const SFX = JSON.parse(fs.readFileSync(path.join(TIMING, "sfx.json"), "utf8"));
const FACE = fs.existsSync(path.join(TIMING, "face.json")) ? JSON.parse(fs.readFileSync(path.join(TIMING, "face.json"), "utf8")) : { available: false, frames: [] };
const FPS = FACE.fps || CFG.video.fps;
const faceAt = (T) => { if (!FACE.available) return null; const f = FACE.frames[Math.min(FACE.frames.length - 1, Math.max(0, Math.round(T * FPS)))]; return f && f[1] !== null ? f.slice(1) : null; };
const overlap = (r, f) => { const w = Math.min(r.r, f[2]) - Math.max(r.l, f[0]), h = Math.min(r.b, f[3]) - Math.max(r.t, f[1]); return w > 0.5 && h > 0.5 ? w * h : 0; };
const HIDES = Object.fromEntries(Object.entries(SFX.rects || {}).map(([k, v]) => [k, v.hides_avatar]));
const faceHits = {}, capHits = {}, boxHits = [];
// moving extras checked besides the capsules: dragged chips, photos, cursors, ripples, flashes
const EXTRA_RE = /-(file|photo|cur\d*|rip|flash)$/;
// only scenes of the current build (sfx.json windows); an older i1.html left in .build/ from a removed insert is not checked
const SCENES = fs.readdirSync(path.join(V3, "compositions")).filter((f) => /^[si]\d+\.html$/.test(f)).map((f) => f.replace(".html", "")).filter((id) => SFX.windows[id]).sort();

(async () => {
  const browser = await chromium.launch();
  const rows = [];
  let bad = 0;
  // caption pills: laid out once from the cap template (every group, at its own y), then tested over the frames each is visible
  const PILL = {};
  {
    const tpl = fs.readFileSync(path.join(V3, "compositions", "cap.html"), "utf8");
    const inner = tpl.replace(/^<template>/, "").replace(/<\/template>\s*$/, "");
    const html = `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;width:1080px;height:1920px;background:#222;overflow:hidden}</style>
<script>window.__timelines={};</script><script src="file://${GSAP}"></script></head><body>${inner}</body></html>`;
    const f = path.join(V3, ".hyperframes", "harness-cap.html");
    fs.mkdirSync(path.dirname(f), { recursive: true });
    fs.writeFileSync(f, html);
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    await page.goto("file://" + f);
    await page.waitForTimeout(300);
    Object.assign(PILL, await page.evaluate(() => Object.fromEntries([...document.querySelectorAll(".cg")].map((g) => { const r = g.querySelector(".cp").getBoundingClientRect(); return [g.id, { l: r.left, t: r.top, r: r.right, b: r.bottom }]; }))));
    await page.close();
    for (const g of SFX.caption_groups || []) {
      const p = PILL[g.id]; if (!p) continue;
      if (CFG.safe_zone.includes_captions && !(p.l >= BOX.x0 - 0.6 && p.r <= BOX.x1 + 0.6 && p.t >= BOX.y0 - 0.6 && p.b <= BOX.y1 + 0.6)) boxHits.push({ id: g.id, text: g.text, p });
      for (let T = g.start; T < g.end - 1e-9; T += 1 / FPS) {
        const f = faceAt(T), a = f ? overlap(p, f) : 0;
        if (a) { const h = faceHits["caption " + g.id + ' "' + g.text + '"'] || (faceHits["caption " + g.id + ' "' + g.text + '"'] = { first: T, last: T, area: 0, rect: p, face: f }); h.last = T; if (a > h.area) { h.area = a; h.rect = p; h.face = f; } }
      }
    }
  }
  for (const sid of SCENES) {
    const tpl = fs.readFileSync(path.join(V3, "compositions", sid + ".html"), "utf8");
    const inner = tpl.replace(/^<template>/, "").replace(/<\/template>\s*$/, "");
    const html = `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;width:1080px;height:1920px;background:#222;overflow:hidden}</style>
<script>window.__timelines={};</script><script src="file://${GSAP}"></script></head><body>${inner}</body></html>`;
    const f = path.join(V3, ".hyperframes", `harness-${sid}.html`);
    fs.mkdirSync(path.dirname(f), { recursive: true });
    fs.writeFileSync(f, html.replace(/src="assets\//g, `src="${V3}/assets/`));
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    await page.goto("file://" + f);
    await page.waitForTimeout(300);
    const res = await page.evaluate(({ sid, EXTRA_RE: rs }) => {
      const tl = window.__timelines[sid];
      const D = tl.duration() || 0;
      const els = /^i\d+$/.test(sid) ? [...document.querySelectorAll(".ic")] : [...document.querySelectorAll(".cap")].concat([...document.querySelectorAll("[id]")].filter((e) => new RegExp(rs).test(e.id)));
      const op = (el) => { let o = 1; for (let e = el; e && e !== document.body; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity); return o; };
      const u = {}; const overflow = {}; const samples = [];
      for (let t = 0; t <= D + 1e-6; t += 0.04) {
        tl.time(Math.min(t, D));
        for (const el of els) {
          if (op(el) < 0.05) continue;
          const r = el.getBoundingClientRect();
          const id = el.id;
          samples.push({ t: +t.toFixed(3), id, l: r.left, tp: r.top, r: r.right, b: r.bottom });
          const a = u[id] || (u[id] = { l: 1e9, t: 1e9, r: -1e9, b: -1e9, t0: t });
          a.l = Math.min(a.l, r.left); a.t = Math.min(a.t, r.top); a.r = Math.max(a.r, r.right); a.b = Math.max(a.b, r.bottom);
          // children must stay inside their capsule once it is fully grown
          if (el.classList.contains("cap") && op(el) > 0.99 && Math.abs(r.width - el.offsetWidth) < 1.5 && Math.abs(r.height - el.offsetHeight) < 1.5) {
            for (const c of el.querySelectorAll("*")) {
              if (getComputedStyle(c).opacity === "0" || (c.closest("svg") && c.tagName !== "svg") || getComputedStyle(c).transform !== "none") continue;
              const cr = c.getBoundingClientRect();
              if (cr.width === 0 || cr.height === 0) continue;
              if (op(c) < 0.05) continue;
              if (cr.left < r.left - 3 || cr.right > r.right + 3 || cr.top < r.top - 3 || cr.bottom > r.bottom + 3)
                overflow[id + " > " + (c.id || c.tagName + "." + c.className)] = [Math.round(cr.left - r.left), Math.round(r.right - cr.right), Math.round(cr.top - r.top), Math.round(r.bottom - cr.bottom)];
            }
          }
        }
      }
      return { u, overflow, samples };
    }, { sid, EXTRA_RE: EXTRA_RE.source });
    const w0 = (SFX.windows[sid] || [0])[0];
    for (const m of res.samples) {
      const T = w0 + m.t, R = { l: m.l, t: m.tp, r: m.r, b: m.b };
      if (!HIDES[sid]) {
        const f = faceAt(T), a = f ? overlap(R, f) : 0;
        if (a) { const h = faceHits[sid + " " + m.id] || (faceHits[sid + " " + m.id] = { first: T, last: T, area: 0, rect: R, face: f }); h.last = T; if (a > h.area) { h.area = a; h.rect = R; h.face = f; } }
      }
      for (const g of SFX.caption_groups || []) {
        if (T >= g.start && T < g.end) { const p = PILL[g.id]; if (p && overlap(R, [p.l, p.t, p.r, p.b])) { const h = capHits[sid + " " + m.id + " / " + g.id] || (capHits[sid + " " + m.id + " / " + g.id] = { first: T, last: T }); h.last = T; } }
      }
    }
    for (const [id, a] of Object.entries(res.u)) {
      const ok = a.l >= BOX.x0 - 0.6 && a.r <= BOX.x1 + 0.6 && a.t >= BOX.y0 - 0.6 && a.b <= BOX.y1 + 0.6;
      if (!ok) bad++;
      rows.push({ scene: sid, id, x0: +a.l.toFixed(1), y0: +a.t.toFixed(1), x1: +a.r.toFixed(1), y1: +a.b.toFixed(1), inside: ok });
    }
    for (const [k, v] of Object.entries(res.overflow)) { bad++; console.log("OVERFLOW", sid, k, "[left,right,top,bottom margins]", v); }
    await page.close();
  }
  await browser.close();
  console.log(`safe box x ${BOX.x0}-${BOX.x1}, y ${BOX.y0}-${BOX.y1}${CFG.safe_zone.includes_captions ? " (one box: captions and graphics)" : "; caption pills are outside this box"}`);
  console.log("scene id x0 y0 x1 y1 inside");
  for (const r of rows) console.log(r.scene, r.id.padEnd(12), String(r.x0).padStart(7), String(r.y0).padStart(7), String(r.x1).padStart(7), String(r.y1).padStart(7), r.inside ? "ok" : "OUTSIDE");
  const nGroups = (SFX.caption_groups || []).length;
  console.log(`captions: ${nGroups} groups` + (CFG.safe_zone.includes_captions ? `, ${boxHits.length} outside the box` : ""));
  for (const b of boxHits) { bad++; console.log("CAPTION OUTSIDE BOX", b.id, JSON.stringify(b.text), [b.p.l, b.p.t, b.p.r, b.p.b].map(Math.round)); }
  if (!FACE.available) console.log("face check: SKIPPED (intro.head has no chin / half-width numbers)");
  else {
    const hits = Object.entries(faceHits);
    console.log(`face check: ${hits.length ? hits.length + " overlap(s)" : "no graphic, caption or logo touches the face zone"} (${Object.keys(HIDES).filter((k) => HIDES[k]).length} scene(s) exempt: hides_avatar)`);
    for (const [k, h] of hits) { bad++; console.log("FACE OVERLAP", k, `t ${h.first.toFixed(2)}-${h.last.toFixed(2)} s`, "rect", [h.rect.l, h.rect.t, h.rect.r, h.rect.b].map(Math.round).join(","), "face", h.face.map(Math.round).join(","), `${Math.round(h.area)} px2`); }
  }
  for (const [k, h] of Object.entries(capHits)) { bad++; console.log("GRAPHIC OVER CAPTION", k, `t ${h.first.toFixed(2)}-${h.last.toFixed(2)} s`); }
  fs.writeFileSync(path.join(TIMING, "safezone.json"), JSON.stringify({ box: BOX, one_box: !!CFG.safe_zone.includes_captions, rows, caption_outside_box: boxHits, face: { available: FACE.available, overlaps: faceHits }, graphic_over_caption: capHits }, null, 1) + "\n");
  console.log(bad ? `FAIL: ${bad} problem(s)` : "PASS: every graphic stays inside the safe box and its capsule" + (FACE.available ? ", and nothing touches the face zone" : ""));
  process.exit(bad ? 1 : 0);
})();
