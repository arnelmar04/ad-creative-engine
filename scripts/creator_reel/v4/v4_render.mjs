// v4 renderer. node v4_render.mjs measure <outdir> | layers <outdir> | stills <outdir> t1,t2,...
import { createRequire } from "node:module";
import { execSync } from "node:child_process";
const { chromium } = createRequire(execSync("npm root -g").toString().trim() + "/")("playwright");
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "../../.."), NAME = process.env.REEL_PROJECT || "creator-reel-sample", proj = path.join(root, "projects", NAME), work = process.env.REEL_WORK ? path.join(root, ".build/reel", NAME) : proj;
const [mode, outdir, arg] = process.argv.slice(2);
const plan = JSON.parse(fs.readFileSync(path.join(proj, "plan.json"), "utf8"));
const style = { media: plan.media, logos: plan.logos };   // the logo and meme files come from plan.json; the look itself is in v4_page.html
const V = JSON.parse(fs.readFileSync(path.join(work, "v4.json"), "utf8"));
const factsFile = path.join(work, "v4-facts.json");
if (!fs.existsSync(factsFile)) { console.error(`ERROR: ${factsFile} missing: run v4_facts.py first (the numbers on the cards are read from the reports, never typed)`); process.exit(2); }
const facts = JSON.parse(fs.readFileSync(factsFile, "utf8"));
const b64 = (f) => "data:image/png;base64," + fs.readFileSync(path.join(proj, f)).toString("base64");
const logos = {};
for (const it of style.logos.items) { const f = style.media.logos[it.key]; if (!f || !fs.existsSync(path.join(proj, f))) { console.error(`ERROR: logo file missing for "${it.key}": ${f}`); process.exit(2); } logos[it.key] = b64(f); }
const frames = {}; const SC = JSON.parse(fs.readFileSync(path.join(root, ".build/v4/screens.json"), "utf8"));
const map = { plan: "plan", agent1: "agent1", agent2: "agent2", agent3: "agent3", "repo-commits": "repo-commits", "repo-diff": "repo-diff", "repo-render": "repo-render" };
for (const n of Object.keys(SC)) { const d = path.join(root, ".build/v4/screens", n); frames[n] = fs.readdirSync(d).filter((f) => f.endsWith(".jpg")).sort().map((f) => "file://" + path.join(d, f)); }
const cfg = { style, T: V.T, captions: V.captions, facts, data: { keyrows: "data:image/png;base64," + fs.readFileSync(path.join(root, ".build/v5/keyrows.png")).toString("base64"), logos, meme: b64(style.media.meme), code_word: b64(style.media.logo_code_word), frames } };
fs.mkdirSync(outdir, { recursive: true });
const fps = 30, N = Math.round(V.duration * fps);
const browser = await chromium.launch(); const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
page.on("pageerror", (e) => { console.error("PAGE ERROR", e.message); });
await page.goto("file://" + path.join(here, "v4_page.html")); await page.evaluate((c) => init(c), cfg); await page.waitForFunction(() => window.__ready === true);
const shotL = async (cls) => { await page.evaluate((c) => { document.body.className = c; }, cls); return page.screenshot({ type: "png", omitBackground: true }); };
const layerShots = async (t) => { const rects = await page.evaluate((x) => render(x), t); const g = await shotL("L-g"), c = await shotL("L-c"); await page.evaluate(() => { document.body.className = ""; }); return { rects, g, c }; };
const pad = (i) => String(i).padStart(4, "0");
if (mode === "measure") { const out = []; for (let i = 0; i < N; i++) { const t = i / fps; out.push({ i, t: +t.toFixed(4), els: await page.evaluate((x) => render(x), t) }); } fs.writeFileSync(path.join(outdir, "rects.json"), JSON.stringify(out)); }
else if (mode === "layers") { fs.mkdirSync(path.join(outdir, "g"), { recursive: true }); fs.mkdirSync(path.join(outdir, "c"), { recursive: true }); const out = [];
  for (let i = 0; i < N; i++) { const t = i / fps, L = await layerShots(t); out.push({ i, t: +t.toFixed(4), els: L.rects }); fs.writeFileSync(path.join(outdir, "g", pad(i) + ".png"), L.g); fs.writeFileSync(path.join(outdir, "c", pad(i) + ".png"), L.c); }
  fs.writeFileSync(path.join(outdir, "rects.json"), JSON.stringify(out)); }
else if (mode === "stills") { for (const t of arg.split(",").map(Number)) { const L = await layerShots(t); fs.writeFileSync(path.join(outdir, `still-${t.toFixed(2)}.png`), L.g); fs.writeFileSync(path.join(outdir, `still-${t.toFixed(2)}-cap.png`), L.c); fs.writeFileSync(path.join(outdir, `still-${t.toFixed(2)}.json`), JSON.stringify(L.rects)); } }
else if (mode === "ink") { // ink: <outdir> "t|id,id,..;id" : per element (alone on the page) the ink box (alpha>25) of its layer, via png dump
  const [tt, ids] = arg.split("|"); const out = {};
  for (const id of ids.split(";")) { await page.evaluate((x) => { window.__only = x.split(","); }, id); const t0 = Number(tt); await page.evaluate((x) => render(x), t0);
    const g = await shotL("L-g"), c = await shotL("L-c"); await page.evaluate(() => { document.body.className = ""; }); const k = id.replace(/,/g, "+"); fs.writeFileSync(path.join(outdir, `ink-${k}-g.png`), g); fs.writeFileSync(path.join(outdir, `ink-${k}-c.png`), c); out[id] = k; }
  await page.evaluate(() => { window.__only = null; }); fs.writeFileSync(path.join(outdir, "ink.json"), JSON.stringify(out)); }
await browser.close();
