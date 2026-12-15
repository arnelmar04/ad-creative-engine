#!/usr/bin/env node
// Numeric safe-zone check for a project's generated graphics (run by `scripts/build.py <project> report`).
//   node scripts/adv/safezone.js <project> [gsap.min.js]  -> prints each graphic's bounding box (union over the whole scene, including
//   float, entrances, exits, dragged chips, cursors) against x 64-888, y 300-960 and the caption pill (y 1000-1060).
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
const CAPY = [CFG.caption.y, CFG.caption.y + CFG.caption.height];
// moving extras checked besides the capsules: dragged chips, photos, cursors, ripples, flashes
const EXTRA_RE = /-(file|photo|cur\d*|rip|flash)$/;
const SCENES = fs.readdirSync(path.join(V3, "compositions")).filter((f) => /^[si]\d+\.html$/.test(f)).map((f) => f.replace(".html", "")).sort();

(async () => {
  const browser = await chromium.launch();
  const rows = [];
  let bad = 0;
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
      const u = {}; const overflow = {};
      for (let t = 0; t <= D + 1e-6; t += 0.04) {
        tl.time(Math.min(t, D));
        for (const el of els) {
          if (op(el) < 0.05) continue;
          const r = el.getBoundingClientRect();
          const id = el.id;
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
      return { u, overflow };
    }, { sid, EXTRA_RE: EXTRA_RE.source });
    for (const [id, a] of Object.entries(res.u)) {
      const ok = a.l >= BOX.x0 - 0.6 && a.r <= BOX.x1 + 0.6 && a.t >= BOX.y0 - 0.6 && a.b <= BOX.y1 + 0.6;
      if (!ok) bad++;
      rows.push({ scene: sid, id, x0: +a.l.toFixed(1), y0: +a.t.toFixed(1), x1: +a.r.toFixed(1), y1: +a.b.toFixed(1), inside: ok });
    }
    for (const [k, v] of Object.entries(res.overflow)) { bad++; console.log("OVERFLOW", sid, k, "[left,right,top,bottom margins]", v); }
    await page.close();
  }
  await browser.close();
  console.log(`safe box x ${BOX.x0}-${BOX.x1}, y ${BOX.y0}-${BOX.y1}; caption pill y ${CAPY[0]}-${CAPY[1]} (fixed, below the box)`);
  console.log("scene id x0 y0 x1 y1 inside");
  for (const r of rows) console.log(r.scene, r.id.padEnd(12), String(r.x0).padStart(7), String(r.y0).padStart(7), String(r.x1).padStart(7), String(r.y1).padStart(7), r.inside ? "ok" : "OUTSIDE");
  fs.writeFileSync(path.join(ROOT, "output", PROJECT, "timing", "safezone.json"), JSON.stringify({ box: BOX, caption: { y0: CAPY[0], y1: CAPY[1] }, rows }, null, 1) + "\n");
  console.log(bad ? `FAIL: ${bad} problem(s)` : "PASS: every graphic stays inside the safe box and inside its capsule");
  process.exit(bad ? 1 : 0);
})();
