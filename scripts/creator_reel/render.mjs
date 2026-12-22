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
cfg.data = { logos: Object.fromEntries(Object.entries(cfg.media.logos).map(([k, f]) => [k, b64(f)])), meme: b64(cfg.media.meme), frames: {} };
for (const name of [...cfg.media.row_clips, "plan-file"]) {
  const d = path.join(root, cfg.media.frames_dir, name);
  cfg.data.frames[name] = fs.readdirSync(d).filter((f) => f.endsWith(".jpg")).sort().slice(0, cfg.media.frame_count).map((f) => "file://" + path.join(d, f));
}
const [mode, outdir, arg, guides] = process.argv.slice(2);
if (process.env.PREVIEW_PLAN_IN) cfg.test_timeline.plan = { in: +process.env.PREVIEW_PLAN_IN, out: null };
cfg.motion.plan = cfg.motion.plan || cfg.motion.card;
fs.mkdirSync(outdir, { recursive: true });
const { fps, width, height } = cfg.canvas, TL = cfg.test_timeline, N = Math.round(TL.duration * fps);
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
await page.goto("file://" + path.join(here, "page.html"));
await page.evaluate((c) => init(c), cfg);
await page.waitForFunction(() => window.__ready === true);
const shot = async (t) => { await page.evaluate((x) => measure(x), t); return page.screenshot({ type: "png" }); };
if (mode === "stills") {
  if (guides === "guides") await page.evaluate(() => setGuides(true));
  for (const t of arg.split(",").map(Number)) fs.writeFileSync(path.join(outdir, `still-${t.toFixed(2)}.png`), await shot(t));
} else {
  const t0 = Date.now();
  const ff = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-framerate", String(fps), "-i", "-", "-c:v", "libx264", "-qp", "10", "-force_key_frames", `0,${((N - 1) / fps).toFixed(4)}`, "-preset", "medium", "-pix_fmt", "yuv420p", "-r", String(fps), path.join(outdir, "silent.mp4")], { stdio: ["pipe", "inherit", "inherit"] });
  const layout = [];
  for (let i = 0; i < N; i++) {
    const t = i / fps;
    const m = await page.evaluate((x) => measure(x), t);
    layout.push({ i, t: +t.toFixed(4), els: m });
    const png = await page.screenshot({ type: "png" });
    if (i === 0) fs.writeFileSync(path.join(outdir, "frame-first.png"), png);
    if (i === N - 1) fs.writeFileSync(path.join(outdir, "frame-last.png"), png);
    if (!ff.stdin.write(png)) await new Promise((r) => ff.stdin.once("drain", r));
  }
  ff.stdin.end(); await new Promise((r) => ff.on("close", r));
  fs.writeFileSync(path.join(outdir, "layout.json"), JSON.stringify(layout));
  // sound events come from the same timeline
  const ev = [], T = cfg.title.strips[0], Ttl = TL.title, Nch = [...T.text].length;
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
