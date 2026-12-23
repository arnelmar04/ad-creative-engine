// Renders the Phase 0 style kit from projects/creator-reel-sample/style.json.
//   node render.mjs video   <outdir>                 -> <outdir>/silent.mp4, layout.json, events.json, frame-first.png, frame-last.png
//   node render.mjs stills  <outdir> t1,t2,... [guides]  -> <outdir>/still-<t>.png
import { createRequire } from "node:module";
import { execSync } from "node:child_process";
const { chromium } = createRequire(execSync("npm root -g").toString().trim() + "/")("playwright");
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const proj = path.resolve(here, "../../projects/creator-reel-sample");
const cfg = JSON.parse(fs.readFileSync(path.join(proj, "style.json"), "utf8"));
for (const k of Object.keys(cfg.fonts)) cfg.fonts[k].url = "file://" + path.join(proj, cfg.fonts[k].file);
// real assets are passed as data URIs (unmodified bytes) so CSS masks work from a file page
const b64 = (f) => "data:image/png;base64," + fs.readFileSync(path.join(proj, f)).toString("base64");
const root = path.resolve(here, "../..");
for (const it of cfg.logos.items) { const f = cfg.media.logos[it.key]; if (!f || !fs.existsSync(path.join(proj, f))) { console.error(`ERROR: logo file missing for "${it.key}": ${f ? path.join(proj, f) : "(no path in style.json media.logos)"}`); process.exit(2); } }   // a missing logo stops the build, it is never skipped
cfg.data = { logos: Object.fromEntries(Object.entries(cfg.media.logos).map(([k, f]) => [k, b64(f)])), meme: b64(cfg.media.meme), code_word: b64(cfg.media.logo_code_word), frames: {} };
if (process.env.SC === "firstcut") { const ff = path.join(proj, "facts.json"); if (!fs.existsSync(ff)) { console.error(`ERROR: ${ff} is missing: run firstcut_facts.py (the scene 7 card shows real numbers from the reports, never typed by hand)`); process.exit(2); } cfg.facts = JSON.parse(fs.readFileSync(ff, "utf8")); const F = cfg.facts; cfg.result.rows = [["Margin violations", String(F.margin)], ["Overlap violations", String(F.overlaps)], ["Motion check", F.motion], ["Loop diff", String(F.loop)]]; cfg.result.source = "facts.json: this reel's own check numbers"; }
for (const name of [...cfg.media.row_clips, "plan-file", "reel-playing", "repo-commits", "repo-diff", "repo-render"]) {
  const d = path.join(root, cfg.media.frames_dir, name);
  cfg.data.frames[name] = fs.readdirSync(d).filter((f) => f.endsWith(".jpg")).sort().slice(0, cfg.media.frame_count).map((f) => "file://" + path.join(d, f));
}
const [mode, outdir, arg, guides] = process.argv.slice(2);
if (process.env.PREVIEW_PLAN_IN) cfg.test_timeline.plan = { in: +process.env.PREVIEW_PLAN_IN, out: null };
cfg.motion.plan = cfg.motion.plan || cfg.motion.card;
// scene mode: SC=shuffle|scenes picks a timeline from style.json "timelines"; the old renderer still draws logos and meme, through a synthetic test timeline
const SC = process.env.SC;
let FC = null, GI = null, GM = null, GF = null;
if (SC === "firstcut") {   // first cut with the real avatar: timeline, captions and per-frame matte come from the firstcut scripts
  FC = JSON.parse(fs.readFileSync(path.join(proj, "firstcut.json"), "utf8")); cfg.timelines.firstcut = FC.stl; cfg.firstcut = true;
  const bd = path.join(root, ".build/firstcut"); GI = JSON.parse(fs.readFileSync(path.join(bd, "global.json"))); GM = fs.readFileSync(path.join(bd, "global-matte.bin")); GF = fs.readFileSync(path.join(bd, "global-face.bin"));
}
const packFrame = (buf, i) => { const o = i * 129600, out = Buffer.alloc(16200); for (let j = 0; j < 129600; j++) if (buf[o + j]) out[j >> 3] |= 128 >> (j & 7); return out.toString("base64"); };
if (SC) {
  const stl = cfg.timelines[SC], far = { in: 9999, out: 10000 };
  cfg.stl = stl; cfg.caption.phrases = FC ? FC.captions : [];
  cfg.test_timeline = { duration: stl.duration, title: { ...far, type_start: 9999, type_dur: 0.6, idle: null }, logos: stl.logos || { github: far, claude: far }, meme: stl.meme || far,
    row: { ...far, forward: [[9999, 10000], [9999, 10000], [9999, 10000]], idle: null }, scene_changes: stl.scene_changes };
  const rep = JSON.parse(fs.readFileSync(path.join(proj, "review/motion-report.json"), "utf8"));   // the previous step's real check numbers
  cfg.result.rows = [["Margin violations", String(rep.layout_check.violation_frames.margin)], ["Overlap violations", String(rep.layout_check.violation_frames.overlap)],
    ["Motion check", rep.motion_check.ok ? "pass" : "FAIL"], ["Loop difference", String(rep.loop_lossless_png.max_abs_diff)]];
  if (cfg.facts) { const F = cfg.facts; cfg.result.rows = [["Margin violations", String(F.margin)], ["Overlap violations", String(F.overlaps)], ["Motion check", F.motion], ["Loop diff", String(F.loop)]]; cfg.result.source = "facts.json: this reel's own check numbers"; }   // first cut: this reel's numbers, not the Phase 0 test loop
}
fs.mkdirSync(outdir, { recursive: true });
const { fps, width, height } = cfg.canvas, TL = cfg.test_timeline, N = Math.round(TL.duration * fps);
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
await page.goto("file://" + path.join(here, "page.html"));
await page.evaluate((c) => init(c), cfg);
await page.waitForFunction(() => window.__ready === true);
const setData = async (t) => { if (FC) { const i = Math.min(GI.length - 1, Math.round(t * fps)); await page.evaluate(([a, b]) => setFrameData(a, b), [packFrame(GM, i), packFrame(GF, i)]); } };
const shot = async (t) => { await setData(t); await page.evaluate((x) => measure(x), t); return page.screenshot({ type: "png", omitBackground: !!FC }); };
// first cut: the graphics layer (no captions), the captions layer, and, while a glass panel is on screen, the glass mask (the compositor blurs the avatar behind it)
const layerShots = async (t) => {
  await setData(t); const meas = await page.evaluate((x) => measure(x), t), face = await page.evaluate(() => window.__face), shotL = async (cls) => { await page.evaluate((c) => { document.body.className = c; }, cls); return page.screenshot({ type: "png", omitBackground: true }); };
  const g = await shotL("L-g"), c = await shotL("L-c"), glass = await page.evaluate(() => Object.values(EL).some((E) => E && E.el && E.el.classList && E.el.classList.contains("glass") && parseFloat(getComputedStyle(E.el).opacity) > 0.004));
  const m = glass ? await shotL("gm L-g") : null; await page.evaluate(() => { document.body.className = ""; }); return { meas, face, g, c, m };
};
if (mode === "stills") {
  if (guides === "guides") await page.evaluate(() => setGuides(true));
  for (const t of arg.split(",").map(Number)) {
    if (!FC) fs.writeFileSync(path.join(outdir, `still-${t.toFixed(2)}.png`), await shot(t));
    else { const L = await layerShots(t); fs.writeFileSync(path.join(outdir, `still-${t.toFixed(2)}.png`), L.g); fs.writeFileSync(path.join(outdir, `still-${t.toFixed(2)}-cap.png`), L.c); if (L.m) fs.writeFileSync(path.join(outdir, `still-${t.toFixed(2)}-glass.png`), L.m); }
    fs.writeFileSync(path.join(outdir, `still-${t.toFixed(2)}.json`), JSON.stringify(await page.evaluate(() => window.__quads)));
  }
} else if (mode === "layers") {      // first cut: every frame as two transparent layers (graphics without captions, captions only) plus layout.json; firstcut_render.py composites them with the avatar
  const layout = []; fs.mkdirSync(path.join(outdir, "g"), { recursive: true }); fs.mkdirSync(path.join(outdir, "c"), { recursive: true });
  for (let i = 0; i < N; i++) {
    const t = i / fps; const L = await layerShots(t); layout.push({ i, t: +t.toFixed(4), els: L.meas, face: L.face });
    fs.writeFileSync(path.join(outdir, "g", `${String(i).padStart(4, "0")}.png`), L.g); fs.writeFileSync(path.join(outdir, "c", `${String(i).padStart(4, "0")}.png`), L.c);
    if (L.m) { fs.mkdirSync(path.join(outdir, "m"), { recursive: true }); fs.writeFileSync(path.join(outdir, "m", `${String(i).padStart(4, "0")}.png`), L.m); }
  }
  fs.writeFileSync(path.join(outdir, "layout.json"), JSON.stringify(layout));
} else if (mode === "measure") {      // layout only, no screenshots (fast): used for the long scenes timeline
  const layout = [];
  for (let i = 0; i < N; i++) { const t = i / fps; await setData(t); const m = await page.evaluate((x) => measure(x), t); layout.push({ i, t: +t.toFixed(4), els: m, face: await page.evaluate(() => window.__face) }); }
  fs.writeFileSync(path.join(outdir, "layout.json"), JSON.stringify(layout));
} else {
  const t0 = Date.now();
  const ff = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-framerate", String(fps), "-i", "-", "-c:v", "libx264", "-qp", "10", "-force_key_frames", `0,${((N - 1) / fps).toFixed(4)}`, "-preset", "medium", "-pix_fmt", "yuv420p", "-r", String(fps), path.join(outdir, "silent.mp4")], { stdio: ["pipe", "inherit", "inherit"] });
  const layout = [];
  for (let i = 0; i < N; i++) {
    const t = i / fps;
    const m = await page.evaluate((x) => measure(x), t);
    layout.push({ i, t: +t.toFixed(4), els: m, face: await page.evaluate(() => window.__face) });
    const png = await page.screenshot({ type: "png" });
    if (i === 0) fs.writeFileSync(path.join(outdir, "frame-first.png"), png);
    if (i === N - 1) fs.writeFileSync(path.join(outdir, "frame-last.png"), png);
    if (!ff.stdin.write(png)) await new Promise((r) => ff.stdin.once("drain", r));
  }
  ff.stdin.end(); await new Promise((r) => ff.on("close", r));
  fs.writeFileSync(path.join(outdir, "layout.json"), JSON.stringify(layout));
  // sound events come from the same timeline
  const ev = [];
  if (SC) {
    const S = cfg.stl, add = (t, kind, label) => ev.push({ t: +(+t).toFixed(4), kind, label });
    for (const [k, D] of Object.entries(S.titles || {})) { const txt = cfg.titles[k].strips[0].text, n = [...txt].length; for (let c = 0; c < n; c++) if (txt[c] !== " ") add(D.in + 0.3 + c * 0.6 / n, "tick", `title ${k} letter ${c + 1}`); }
    if (S.reel) add(S.reel.in, "pop", "reel card rises"); if (S.plan) add(S.plan.in, "pop", "plan card rises"); if (S.result) add(S.result.in, "pop", "result card rises");
    for (const k of Object.keys(S.logos || {})) add(S.logos[k].in, "pop", k + " logo pops out");
    if (S.meme) add(S.meme.in, "pop", "meme rises"); if (S.pill) add(S.pill.in, "pop", "pill rises");
    for (const R of [S.row, S.row6]) if (R) for (let i = 0; i < 3; i++) add(R.in + i * cfg.motion.row.stagger, "pop", "row card " + (i + 1) + " rises");
    if (S.row && S.row.shuffles) S.row.shuffles.forEach((s) => add(s.grow, "click", "agent " + (s.agent + 1) + " screen grows"));
    if (S.solo) add(S.solo.in, "pop", "big agent screen rises");
    (S.scene_changes || []).forEach((s, i) => add(s, "tick", "scene change " + (i + 1)));
    ev.sort((a, b) => a.t - b.t); fs.writeFileSync(path.join(outdir, "events.json"), JSON.stringify({ duration: TL.duration, events: ev }, null, 1));
    fs.writeFileSync(path.join(outdir, "render-seconds.txt"), String(((Date.now() - t0) / 1000).toFixed(1))); await browser.close(); process.exit(0);
  }
  const T = cfg.title.strips[0], Ttl = TL.title, Nch = [...T.text].length;
  for (let k = 0; k < Nch; k++) if (T.text[k] !== " ") ev.push({ t: +(Ttl.type_start + k * Ttl.type_dur / Nch).toFixed(4), kind: "tick", label: "title letter " + (k + 1) });
  for (const k of Object.keys(TL.logos)) ev.push({ t: TL.logos[k].in, kind: "pop", label: k + " logo pops out from behind the head" });
  ev.push({ t: TL.meme.in, kind: "pop", label: "meme rises" });
  for (let i = 0; i < 3; i++) ev.push({ t: +(TL.row.in + i * cfg.motion.row.stagger).toFixed(4), kind: "pop", label: "row card " + (i + 1) + " rises" });
  TL.scene_changes.forEach((s, i) => ev.push({ t: s, kind: "tick", label: "scene change " + (i + 1), db: 0 }));
  TL.row.forward.forEach((w, i) => ev.push({ t: w[0], kind: "click", label: "named card " + (i + 1) + " lifts" }));
  for (const ph of cfg.caption.phrases) ph.words.forEach((w, i) => ev.push({ t: +(ph.start + i * ph.word_dur).toFixed(4), kind: "tick", label: "caption word " + w, db: cfg.sounds.caption_tick_db }));
  ev.sort((a, b) => a.t - b.t);
  fs.writeFileSync(path.join(outdir, "events.json"), JSON.stringify({ duration: TL.duration, events: ev }, null, 1));
  fs.writeFileSync(path.join(outdir, "render-seconds.txt"), String(((Date.now() - t0) / 1000).toFixed(1)));
}
await browser.close();
