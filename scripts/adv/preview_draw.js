#!/usr/bin/env node
// Draw scenes from a preview pack in headless Chromium (used by `build.py <project> preview-pack-test`).
//   node scripts/adv/preview_draw.js <pack.json> <out dir> '[[name, key, look, width|null, height|null, x|null, y|null, "sceneId"|null], ...]'
// Needs no network and no GSAP: the pack's `draw` function is the only code that runs.
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const [PACK, OUT, JOBS] = process.argv.slice(2);
const pack = JSON.parse(fs.readFileSync(PACK, "utf8"));
const BG = "#26403a";
(async () => {
  const b = await chromium.launch();
  fs.mkdirSync(OUT, { recursive: true });
  const res = {};
  for (const [name, key, look, w, h, x, y, sid] of JSON.parse(JOBS)) {
    const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
    await p.setContent(`<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;width:1080px;height:1920px;overflow:hidden;background:${BG}}#h{position:absolute;left:0;top:0;width:1080px;height:1920px}</style></head><body><div id="h"></div></body></html>`);
    res[name] = await p.evaluate(([src, pk, args]) => {
      const drawScene = new Function("return " + src)();
      const sc = args[7] ? pk.scenes.find((s) => s.id === args[7]) : null;
      const info = drawScene(pk, document.getElementById("h"), { key: args[0], look: args[1], width: args[2], height: args[3], x: args[4], y: args[5], texts: sc ? sc.texts : undefined });
      const root = document.getElementById("h").shadowRoot;
      info.media = [...root.querySelectorAll(".lg, .pimg")].map((e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; });
      return info;
    }, [pack.draw, pack, [key, look, w, h, x, y, sid]]);
    await p.waitForTimeout(150);
    await p.screenshot({ path: path.join(OUT, name + ".png") });
    await p.close();
  }
  await b.close();
  process.stdout.write(JSON.stringify(res));
})();
