#!/usr/bin/env node
// Resting state of every scene element, for the preview pack (scripts/adv/preview.py).
//   node scripts/adv/preview_rest.js <graphics dir> <gsap.min.js> '[["s1", 6.4], ...]'   (scene id, local seconds of the resting frame)
// Loads each scene template in headless Chromium, seeks the paused timeline to the resting time and prints, per element id, the inline style
// properties the animation set (opacity, transform, colour, ...) and the text of leaf elements that changed since time 0 (typed text, counters).
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const [V3, GS, SHOTS, STILLS] = process.argv.slice(2);   // STILLS (optional): a folder, one PNG per scene of the resting frame over a flat colour
const BG = "#26403a";
const shots = JSON.parse(SHOTS);
const PROPS = ["opacity", "visibility", "transform", "color", "background-color", "border-color", "stroke-dashoffset"];
(async () => {
  const b = await chromium.launch();
  const out = {};
  for (const [sid, t] of shots) {
    const tpl = fs.readFileSync(path.join(V3, "compositions", sid + ".html"), "utf8");
    const inner = tpl.replace(/^<template>/, "").replace(/<\/template>\s*$/, "");
    const html = `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;width:1080px;height:1920px;overflow:hidden;background:${BG}${process.env.ADV_BG ? ` url(file://${process.env.ADV_BG}) 0 0/1080px 1920px no-repeat` : ""}}</style>` +
      `<script>window.__timelines={};</script><script src="file://${GS}"></script></head><body>${inner}</body></html>`;
    const f = path.join(V3, ".hyperframes", `rest-${sid}.html`);
    fs.mkdirSync(path.dirname(f), { recursive: true });
    fs.writeFileSync(f, html.replace(/src="assets\//g, `src="${V3}/assets/`));
    const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
    await p.goto("file://" + f);
    await p.waitForTimeout(300);
    out[sid] = await p.evaluate(([id, tt, props]) => {
      const tl = window.__timelines[id];
      const els = [...document.querySelectorAll("#root [id]")].filter((e) => e.id.startsWith(id + "-"));
      tl.time(0);
      const t0 = {};
      els.forEach((e) => { if (!e.children.length) t0[e.id] = e.textContent; });
      tl.time(tt);
      const r = {};
      els.forEach((e) => {
        const s = {};
        props.forEach((k) => { const v = e.style.getPropertyValue(k); if (v) s[k] = v; });
        const o = {};
        if (Object.keys(s).length) o.s = s;
        if (!e.children.length && e.textContent !== t0[e.id]) o.t = e.textContent;
        if (Object.keys(o).length) r[e.id] = o;
        e.querySelectorAll(":scope > svg").forEach((v) => {      // animated icons without an id of their own (tick marks): addressed as "<id> svg"
          const sv = {};
          props.forEach((k) => { const x = v.style.getPropertyValue(k); if (x) sv[k] = x; });
          if (Object.keys(sv).length) r[e.id + " svg"] = { s: sv };
        });
      });
      return r;
    }, [sid, t, PROPS]);
    if (STILLS) {
      fs.mkdirSync(STILLS, { recursive: true });
      await p.waitForTimeout(200);
      await p.screenshot({ path: path.join(STILLS, sid + ".png") });
    }
    await p.close();
  }
  await b.close();
  process.stdout.write(JSON.stringify(out));
})();
