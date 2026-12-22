#!/usr/bin/env python3
"""Phase 0 driver: renders the 6 s test video and the still sheet, makes the sounds, mixes them, runs every check, writes review/report.json.
usage: python3 scripts/creator_reel/phase0.py      (foreground, about 20 s)"""
import json, subprocess, sys, time, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]; P = ROOT / "projects/creator-reel-sample"; R = P / "review"; HERE = Path(__file__).parent
W = ROOT / ".build/creator-reel-sample"; W.mkdir(parents=True, exist_ok=True); R.mkdir(parents=True, exist_ok=True)
def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode and "check.py" not in str(a[1]): raise SystemExit(f"FAILED {a}\n{r.stdout}{r.stderr}")
    return r
t0 = time.time()
run("python3", HERE / "prep_media.py")
run("node", HERE / "render.mjs", "video", W)
render_s = float((W / "render-seconds.txt").read_text())
snd = json.loads(run("python3", HERE / "sounds.py", "make", P / "sounds").stdout)
mix = json.loads(run("python3", HERE / "sounds.py", "mix", P / "sounds", W / "events.json", W / "mix.wav").stdout)
out = R / "motion-test-6s.mp4"
run("ffmpeg", "-v", "error", "-y", "-i", W / "silent.mp4", "-i", W / "mix.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out)
dur = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out).stdout)
lay = run("python3", HERE / "check.py", "layout", W / "layout.json"); lay_j = json.loads(lay.stdout)
mot = json.loads(run("python3", HERE / "check.py", "motion", W / "layout.json").stdout)
sta = json.loads(run("python3", HERE / "check.py", "static", W / "layout.json").stdout)
loop = json.loads(run("python3", HERE / "check.py", "loop", W / "frame-first.png", W / "frame-last.png").stdout)
LAST = int(round(json.loads((P / "style.json").read_text())["test_timeline"]["duration"] * 30)) - 1
for n, k in (("first", 0), ("last", LAST)):
    run("ffmpeg", "-v", "error", "-y", "-i", out, "-vf", f"select=eq(n\\,{k})", "-vsync", "0", "-frames:v", "1", W / f"mp4-{n}.png")
loop_mp4 = json.loads(run("python3", HERE / "check.py", "loop", W / "mp4-first.png", W / "mp4-last.png").stdout)
# still sheet
cfg = json.loads((P / "style.json").read_text())
tiles = [("TITLE in: slide + fade (t 0.10)", .10), ("TITLE in: typing (t 0.45)", .45), ("TITLE hold (t 1.00)", 1.00), ("TITLE out: hard pop (t 1.45)", 1.45),
         ("LOGOS in: from behind head (t 1.62)", 1.62), ("LOGOS bounce (t 1.80)", 1.80), ("LOGOS shine sweep (t 2.25)", 2.25), ("LOGOS out: sink behind head (t 2.75)", 2.75),
         ("MEME in: rising (t 3.05)", 3.05), ("MEME in: bounce (t 3.20)", 3.20), ("MEME hold, 2% drift (t 4.00)", 4.00), ("MEME out: sinking (t 4.80)", 4.80),
         ("ROW in: staggered (t 5.00)", 5.00), ("ROW in: staggered (t 5.20)", 5.20), ("ROW hold, card 2 glow + lift (t 5.85)", 5.85), ("ROW out: sinking (t 6.45)", 6.45)]
extra = [2.25, 2.32, 1.99]   # full-size logo crops: github shine, claude shine, plain hold (both)
run("node", HERE / "render.mjs", "stills", W / "stills", ",".join(str(t) for _, t in tiles), "guides")
run("node", HERE / "render.mjs", "stills", W / "stills-plain", ",".join(str(t) for t in extra))
TW, TH, LH = 360, 640, 44
sheet = Image.new("RGB", (TW * 4, (TH + LH) * 4), (20, 20, 22)); d = ImageDraw.Draw(sheet)
font = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 17) if Path("/usr/share/fonts/opentype/inter/Inter-Bold.otf").exists() else ImageFont.load_default()
for i, (lab, t) in enumerate(tiles):
    x, y = (i % 4) * TW, (i // 4) * (TH + LH)
    sheet.paste(Image.open(W / "stills" / f"still-{t:.2f}.png").convert("RGB").resize((TW, TH), Image.LANCZOS), (x, y + LH)); d.text((x + 8, y + 12), lab, fill=(235, 235, 235), font=font)
sheet.save(R / "motion-sheet.png")
# logos at full size (1:1 crops of the 1080x1920 frame, no guides)
crops = {"github": (30, 560, 560, 1060), "claude": (560, 540, 1080, 1060)}
fs = Image.new("RGB", (530 + 520 + 20, 500 * 2 + 20 + 60), (20, 20, 22)); fd = ImageDraw.Draw(fs)
for row, (name, tt) in enumerate((("github", 2.25), ("claude", 2.32))):
    im = Image.open(W / "stills-plain" / f"still-{tt:.2f}.png").convert("RGB").crop(crops[name])
    fs.paste(im, (0, 30 + row * 530)); fd.text((8, 6 + row * 530), f"{name} logo, 1:1, shine sweep (t {tt})", fill=(235, 235, 235), font=font)
for row, name in enumerate(("github", "claude")):
    im = Image.open(W / "stills-plain" / "still-1.99.png").convert("RGB").crop(crops[name])
    fs.paste(im, (545, 30 + row * 530)); fd.text((553, 6 + row * 530), f"{name} logo, 1:1, hold (t 1.99)", fill=(235, 235, 235), font=font)
fs.save(R / "motion-logos-fullsize.png")
# plan file card preview (full build scene 2 geometry, shown only here) and the report-only measurements
import os
pt = [6.8, 8.3, 9.8, 10.7]
env = dict(os.environ, PREVIEW_PLAN_IN="6.3")
r_ = subprocess.run(["node", str(HERE / "render.mjs"), "stills", str(W / "stills-plan"), ",".join(str(t) for t in pt), "guides"], capture_output=True, text=True, env=env)
if r_.returncode: raise SystemExit(r_.stderr)
ps = Image.new("RGB", (4 * 420, 1000 + 40), (20, 20, 22)); pd = ImageDraw.Draw(ps)
for n, t in enumerate(pt):
    im = Image.open(W / "stills-plan" / f"still-{t:.2f}.png").convert("RGB").crop((420, 250, 880, 1230)); im.thumbnail((420, 1000)); ps.paste(im, (n * 420, 40)); pd.text((n * 420 + 8, 10), f"plan card, clip time {t - 6.3:.1f} s", fill=(235, 235, 235), font=font)
ps.save(R / "motion-plan-card.png")
(R / "motion-card-measurements.json").write_text(run("python3", HERE / "measure_cards.py").stdout)
# cleaned recordings: first frame of each processed clip
strip = Image.new("RGB", (5 * 300, 640 + 40), (20, 20, 22)); sd = ImageDraw.Draw(strip)
for n, name in enumerate(("agent1-typing", "agent2-searching", "agent3-results", "plan-file", "reel-playing")):
    run("ffmpeg", "-v", "error", "-y", "-i", ROOT / f"projects/creator-reel-sample/assets/processed/{name}.mp4", "-frames:v", "1", W / f"proc-{name}.png")
    im = Image.open(W / f"proc-{name}.png").convert("RGB"); im.thumbnail((300, 640)); strip.paste(im, (n * 300, 40)); sd.text((n * 300 + 8, 10), name, fill=(235, 235, 235), font=font)
strip.save(R / "motion-recordings-cropped.png")

shutil.copy(W / "events.json", R / "motion-sound-events.json")
rep = dict(video=str(out.relative_to(ROOT)), video_duration_s=round(dur, 3), frames=int(round(dur * 30)), size=[1080, 1920], fps=30,
           render_seconds_frames=render_s, total_seconds_all_steps=round(time.time() - t0, 1), sounds=snd, mix=mix, layout_check=lay_j, motion_check=mot, static=sta, loop_lossless_png=loop, loop_decoded_mp4=loop_mp4)
(R / "motion-report.json").write_text(json.dumps(rep, indent=1))
print(json.dumps(rep, indent=1)); sys.exit(0 if lay_j["ok"] else 1)
