#!/usr/bin/env node
// Numeric safe-zone check for ai-ad-portfolio v3.
//   node scripts/check_v3_safezone.js  -> prints each graphic's bounding box (union over the whole scene, including
//   float, entrances, exits, dragged chips, cursors) against x 64-888, y 300-960 and the caption pill (y 1000-1060).
// It loads each scene template in headless Chromium with the vendored GSAP and seeks the paused timeline every 40 ms.
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "..");
const V3 = path.join(ROOT, "output/ai-ad-portfolio/v3");
const GSAP = process.argv[2] || "/root/.npm/_npx/12484af0ccde23df/node_modules/hyperframes/dist/vendor/npm/gsap@3.15.0/dist/gsap.min.js";
const BOX = { x0: 64, x1: 888, y0: 300, y1: 960 };
const EXTRA = ["#s1-file", "#s1-photo", "#s1-cur1", "#s1-cur2", "#s6-cur", "#s6-rip", "#s6-flash"];
const SCENES = ["s1", "s2", "s3", "s4", "s5", "s6"];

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
    const res = await page.evaluate(({ sid, EXTRA }) => {
      const tl = window.__timelines[sid];
      const D = tl.duration() || 0;
      const els = [...document.querySelectorAll(".cap")].concat(EXTRA.map((s) => document.querySelector(s)).filter(Boolean));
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
    }, { sid, EXTRA });
    for (const [id, a] of Object.entries(res.u)) {
      const ok = a.l >= BOX.x0 - 0.6 && a.r <= BOX.x1 + 0.6 && a.t >= BOX.y0 - 0.6 && a.b <= BOX.y1 + 0.6;
      if (!ok) bad++;
      rows.push({ scene: sid, id, x0: +a.l.toFixed(1), y0: +a.t.toFixed(1), x1: +a.r.toFixed(1), y1: +a.b.toFixed(1), inside: ok });
    }
    for (const [k, v] of Object.entries(res.overflow)) { bad++; console.log("OVERFLOW", sid, k, "[left,right,top,bottom margins]", v); }
    await page.close();
  }
  await browser.close();
  console.log("safe box x 64-888, y 300-960; caption pill x 64-888 y 1000-1060 (fixed, below the box)");
  console.log("scene id x0 y0 x1 y1 inside");
  for (const r of rows) console.log(r.scene, r.id.padEnd(12), String(r.x0).padStart(7), String(r.y0).padStart(7), String(r.x1).padStart(7), String(r.y1).padStart(7), r.inside ? "ok" : "OUTSIDE");
  fs.writeFileSync(path.join(ROOT, "output/ai-ad-portfolio/timing/safezone-v3.json"), JSON.stringify({ box: BOX, caption: { y0: 1000, y1: 1060 }, rows }, null, 1) + "\n");
  console.log(bad ? `FAIL: ${bad} problem(s)` : "PASS: every graphic stays inside the safe box and inside its capsule");
  process.exit(bad ? 1 : 0);
})();
