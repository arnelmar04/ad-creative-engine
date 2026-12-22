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
for n, k in (("first", 0), ("last", 179)):
    run("ffmpeg", "-v", "error", "-y", "-i", out, "-vf", f"select=eq(n\\,{k})", "-vsync", "0", "-frames:v", "1", W / f"mp4-{n}.png")
loop_mp4 = json.loads(run("python3", HERE / "check.py", "loop", W / "mp4-first.png", W / "mp4-last.png").stdout)
# still sheet
cfg = json.loads((P / "style.json").read_text())
tiles = [("TITLE in: slide + fade (t 0.10)", .10), ("TITLE in: typing (t 0.45)", .45), ("TITLE hold (t 2.00)", 2.00), ("TITLE out: hard pop (t 3.55)", 3.55),
         ("STICKER in: from behind head (t 0.65)", .65), ("STICKER overshoot (t 0.78)", .78), ("STICKER hold (t 1.50)", 1.50), ("STICKER out: slide left (t 2.45)", 2.45),
         ("CARD in: rising (t 2.60)", 2.60), ("CARD in: overshoot (t 2.75)", 2.75), ("CARD hold, 2% drift (t 3.40)", 3.40), ("CARD out: sinking (t 4.00)", 4.00),
         ("ROW in: staggered (t 4.30)", 4.30), ("ROW in: staggered (t 4.50)", 4.50), ("ROW hold, card 2 glow + lift (t 5.10)", 5.10), ("ROW out: sinking (t 5.70)", 5.70)]
run("node", HERE / "render.mjs", "stills", W / "stills", ",".join(str(t) for _, t in tiles), "guides")
TW, TH, LH = 360, 640, 44
sheet = Image.new("RGB", (TW * 4, (TH + LH) * 4), (20, 20, 22)); d = ImageDraw.Draw(sheet)
font = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 17) if Path("/usr/share/fonts/opentype/inter/Inter-Bold.otf").exists() else ImageFont.load_default()
for i, (lab, t) in enumerate(tiles):
    x, y = (i % 4) * TW, (i // 4) * (TH + LH)
    sheet.paste(Image.open(W / "stills" / f"still-{t:.2f}.png").convert("RGB").resize((TW, TH), Image.LANCZOS), (x, y + LH)); d.text((x + 8, y + 12), lab, fill=(235, 235, 235), font=font)
sheet.save(R / "motion-sheet.png")
shutil.copy(W / "events.json", R / "motion-sound-events.json")
rep = dict(video=str(out.relative_to(ROOT)), video_duration_s=round(dur, 3), frames=int(round(dur * 30)), size=[1080, 1920], fps=30,
           render_seconds_frames=render_s, total_seconds_all_steps=round(time.time() - t0, 1), sounds=snd, mix=mix, layout_check=lay_j, motion_check=mot, static=sta, loop_lossless_png=loop, loop_decoded_mp4=loop_mp4)
(R / "motion-report.json").write_text(json.dumps(rep, indent=1))
print(json.dumps(rep, indent=1)); sys.exit(0 if lay_j["ok"] else 1)
