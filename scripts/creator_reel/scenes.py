#!/usr/bin/env python3
"""Scenes driver: renders the ~8 s shuffle test (with the same soft sounds), measures the whole 43 s scenes timeline, makes the still sheet and runs every check.
usage: python3 scripts/creator_reel/scenes.py     (foreground)"""
import json, os, subprocess, sys, time, shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]; P = ROOT / "projects/creator-reel-sample"; R = P / "review"; HERE = Path(__file__).parent
W = ROOT / ".build/creator-reel-sample"; (W / "shuffle").mkdir(parents=True, exist_ok=True); (W / "scenes").mkdir(exist_ok=True)
CFG = json.loads((P / "style.json").read_text())
def run(*a, env=None, ok=False):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True, env=dict(os.environ, **(env or {})))
    if r.returncode and not ok: raise SystemExit(f"FAILED {a}\n{r.stdout[-1500:]}{r.stderr[-1500:]}")
    return r
t0 = time.time()
# 1. shuffle test video
run("node", HERE / "render.mjs", "video", W / "shuffle", env={"SC": "shuffle"}); render_s = float((W / "shuffle/render-seconds.txt").read_text())
snd = json.loads(run("python3", HERE / "sounds.py", "make", P / "sounds").stdout)
mix = json.loads(run("python3", HERE / "sounds.py", "mix", P / "sounds", W / "shuffle/events.json", W / "shuffle/mix.wav").stdout)
out = R / "motion-shuffle-6s.mp4"
run("ffmpeg", "-v", "error", "-y", "-i", W / "shuffle/silent.mp4", "-i", W / "shuffle/mix.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out)
dur = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out).stdout)
L = W / "shuffle/layout.json"
lay = json.loads(run("python3", HERE / "check.py", "layout", L, ok=True).stdout); mot = json.loads(run("python3", HERE / "check.py", "motion", L, ok=True).stdout)
sta = json.loads(run("python3", HERE / "check.py", "static", L, ok=True).stdout); loop = json.loads(run("python3", HERE / "check.py", "loop", W / "shuffle/frame-first.png", W / "shuffle/frame-last.png", ok=True).stdout)
LAST = int(round(CFG["timelines"]["shuffle"]["duration"] * 30)) - 1
for n, k in (("first", 0), ("last", LAST)): run("ffmpeg", "-v", "error", "-y", "-i", out, "-vf", f"select=eq(n\\,{k})", "-vsync", "0", "-frames:v", "1", W / f"shuf-mp4-{n}.png")
loop_mp4 = json.loads(run("python3", HERE / "check.py", "loop", W / "shuf-mp4-first.png", W / "shuf-mp4-last.png", ok=True).stdout)
# 2. whole scenes timeline: layout only
run("node", HERE / "render.mjs", "measure", W / "scenes", env={"SC": "scenes"})
SL = W / "scenes/layout.json"
lay_s = json.loads(run("python3", HERE / "check.py", "layout", SL, ok=True).stdout); mot_s = json.loads(run("python3", HERE / "check.py", "motion", SL, ok=True).stdout)
# 3. still sheet
tiles = [("1 title", 1.0), ("1 reel card", 4.4), ("2a plan", 8.3), ("2a logos", 11.6), ("2b result", 14.8), ("3 agent 1 big", 18.5), ("3 agent 2 big", 19.8), ("3 agent 3 big", 21.1),
         ("3 swap 1 to 2", 18.98), ("4 three rules", 24.5), ("5 real screens", 27.8), ("6 a few at a time", 31.8), ("7 meme", 35.6), ("9 comment reel", 40.0)]
run("node", HERE / "render.mjs", "stills", W / "scenes/stills", ",".join(str(t) for _, t in tiles), env={"SC": "scenes"})
tiles8 = [("8 row of three", 0.8), ("8 zoom: my repo", 1.9), ("8 zoom: change a line", 3.2), ("8 zoom: the new cut", 4.5)]
run("node", HERE / "render.mjs", "stills", W / "scenes/stills8", ",".join(str(t) for _, t in tiles8), env={"SC": "scene8"})
tiles = tiles + tiles8
TW, TH, LH = 360, 640, 44
sheet = Image.new("RGB", (TW * 4, (TH + LH) * ((len(tiles) + 3) // 4)), (20, 20, 22)); d = ImageDraw.Draw(sheet)
font = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 17) if Path("/usr/share/fonts/opentype/inter/Inter-Bold.otf").exists() else ImageFont.load_default()
H = CFG["zones"]["person_head"]; k = TW / 1080
for i, (lab, t) in enumerate(tiles):
    x, y = (i % 4) * TW, (i // 4) * (TH + LH)
    sd = "stills8" if lab.startswith("8 ") else "stills"
    im = Image.open(W / f"scenes/{sd}/still-{t:.2f}.png").convert("RGB").resize((TW, TH), Image.LANCZOS)
    dd = ImageDraw.Draw(im)
    if lab[:2] in ("3 ", "5 ") or lab.startswith("1 reel") or lab.startswith("8 zoom"):
        dd.ellipse([H["x"] * k, H["y"] * k, (H["x"] + H["w"]) * k, (H["y"] + H["h"]) * k], outline=(255, 214, 10), width=2)
        for kk, quads in json.loads((W / f"scenes/{sd}/still-{t:.2f}.json").read_text()).items():
            for qq in quads: dd.polygon([(a * k, b * k) for a, b in qq["q"]], outline=(0, 230, 255) if "number" in qq["name"] else (255, 0, 200))
    sheet.paste(im, (x, y + LH)); d.text((x + 8, y + 12), f"{lab} (t {t})", fill=(235, 235, 235), font=font)
d.text((2 * TW + 8, 4 * (TH + LH) + 12), "outlines: yellow = head, magenta = key rows (agent 3 table: magenta labels, cyan numbers)", fill=(255, 214, 10), font=font)
sheet.save(R / "motion-scenes-sheet.png")
# 4. text size inside each big screen (slice at final width)
def bands(mask, min_h=3, gap=2):
    rows = np.flatnonzero(mask.sum(1) >= 2); o = []
    if not len(rows): return o
    s = p = rows[0]
    for r in rows[1:]:
        if r - p > gap: o.append((s, p)); s = r
        p = r
    o.append((s, p)); return [(a, b) for a, b in o if b - a + 1 >= min_h]
FR = ROOT / CFG["media"]["frames_dir"]; txt = {}
for ag in CFG["agents"]:
    fl = sorted((FR / ag["clip"]).glob("*.jpg")); hs = []
    for kk in np.linspace(0, len(fl) - 1, 10).astype(int):
        im = Image.open(fl[kk]); w, h = im.size; sc = CFG["zones"]["big"]["w"] / w; m = np.array(im.convert("L")).astype(int) > 120
        a0, a1 = 0, h
        for a, b in bands(m[a0:a1]):
            cols = np.flatnonzero(m[a0 + a:a0 + b + 1].any(0))
            if cols.max() - cols.min() < 60 or b - a + 1 > 60: continue
            hs.append((b - a + 1) * sc)
    hs = np.array(sorted(hs)); txt[ag["clip"]] = dict(final_width_px=CFG["zones"]["big"]["w"], median_line_px=round(float(np.median(hs)), 1), smallest_line_px=round(float(hs[0]), 1), p10_line_px=round(float(np.percentile(hs, 10)), 1), lines_measured=int(len(hs)))
(R / "motion-scenes-text-sizes.json").write_text(json.dumps(txt, indent=1))
# 5. scene 8 test video (7 s) with the same soft sounds
(W / "scene8").mkdir(exist_ok=True)
run("node", HERE / "render.mjs", "video", W / "scene8", env={"SC": "scene8"}); render8 = float((W / "scene8/render-seconds.txt").read_text())
run("python3", HERE / "sounds.py", "mix", P / "sounds", W / "scene8/events.json", W / "scene8/mix.wav")
mix8 = json.loads(run("python3", HERE / "sounds.py", "mix", P / "sounds", W / "scene8/events.json", W / "scene8/mix.wav").stdout)
out8 = R / "motion-scene8-6s.mp4"
run("ffmpeg", "-v", "error", "-y", "-i", W / "scene8/silent.mp4", "-i", W / "scene8/mix.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out8)
dur8 = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out8).stdout)
L8 = W / "scene8/layout.json"
lay8 = json.loads(run("python3", HERE / "check.py", "layout", L8, ok=True).stdout); mot8 = json.loads(run("python3", HERE / "check.py", "motion", L8, ok=True).stdout)
sta8 = json.loads(run("python3", HERE / "check.py", "static", L8, ok=True).stdout); loop8 = json.loads(run("python3", HERE / "check.py", "loop", W / "scene8/frame-first.png", W / "scene8/frame-last.png", ok=True).stdout)
LAST8 = int(round(CFG["timelines"]["scene8"]["duration"] * 30)) - 1
for n, k in (("first", 0), ("last", LAST8)): run("ffmpeg", "-v", "error", "-y", "-i", out8, "-vf", f"select=eq(n\\,{k})", "-vsync", "0", "-frames:v", "1", W / f"s8-mp4-{n}.png")
loop8_mp4 = json.loads(run("python3", HERE / "check.py", "loop", W / "s8-mp4-first.png", W / "s8-mp4-last.png", ok=True).stdout)
txt8 = {}
for ag in CFG["agents8"]:
    fl = sorted((FR / ag["clip"]).glob("*.jpg")); hs = []
    for kk in np.linspace(0, len(fl) - 1, 10).astype(int):
        im = Image.open(fl[kk]); w, h = im.size; sc = CFG["zones"]["big"]["w"] / w; m = np.array(im.convert("L")).astype(int) > 120
        for a, b in bands(m):
            cols = np.flatnonzero(m[a:b + 1].any(0))
            if cols.max() - cols.min() < 60 or b - a + 1 > 60: continue
            hs.append((b - a + 1) * sc)
    hs = np.array(sorted(hs)); txt8[ag["clip"]] = dict(final_width_px=CFG["zones"]["big"]["w"], median_line_px=round(float(np.median(hs)), 1), smallest_line_px=round(float(hs[0]), 1), p10_line_px=round(float(np.percentile(hs, 10)), 1), lines_measured=int(len(hs)))
(R / "motion-scene8-report.json").write_text(json.dumps(dict(video=str(out8.relative_to(ROOT)), duration_s=round(dur8, 3), render_seconds_frames=render8, mix=mix8, layout=lay8, motion=mot8, static=sta8, loop_lossless_png=loop8, loop_decoded_mp4=loop8_mp4, text_sizes=txt8), indent=1))
print("SCENE8", dur8, lay8["ok"], lay8["violation_frames"], lay8["failures"][:6]); print(lay8["numbers"]["key_covered_px_by_row_at_hold"], lay8["numbers"]["key_px"], lay8["numbers"]["face_covered_px_max"])
print(mot8["ok"], mot8["failures"][:4], mot8["smallest_move_px"], mot8["graphics_checked"], mot8["appear_disappear_events_checked"], sta8["longest_static_any_element_s"], loop8["max_abs_diff"], loop8_mp4["max_abs_diff"], mix8["mix_lufs_integrated"], mix8["mix_true_peak_dbtp"], txt8)
shutil.copy(W / "shuffle/events.json", R / "motion-shuffle-sound-events.json")
rep = dict(video=str(out.relative_to(ROOT)), video_duration_s=round(dur, 3), render_seconds_frames=render_s, total_seconds_all_steps=round(time.time() - t0, 1), sounds=snd, mix=mix,
           shuffle_layout=lay, shuffle_motion=mot, shuffle_static=sta, loop_lossless_png=loop, loop_decoded_mp4=loop_mp4, scenes_layout=lay_s, scenes_motion=mot_s, text_sizes_big_screens=txt)
(R / "motion-scenes-report.json").write_text(json.dumps(rep, indent=1))
print(json.dumps({k: rep[k] for k in ("video_duration_s", "render_seconds_frames", "total_seconds_all_steps")}))
for nm, l in (("shuffle", lay), ("scenes", lay_s)): print(nm, l["ok"], l["violation_frames"], l["failures"][:8], l["numbers"])
print("motion", mot["ok"], mot["failures"][:5], mot_s["ok"], mot_s["failures"][:5])
