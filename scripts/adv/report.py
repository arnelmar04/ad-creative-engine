"""report: durations, loudness, SFX-to-voice table, numeric safe-zone check, stills. Exit code 1 if a hard check fails."""
import json
import subprocess
from pathlib import Path

from . import cfgmod, face


def draw_marks(img, C, tm, t):
    """Draw on a still (PIL image, 1080x1920): the safe box in green, the face zone at time t in red, the app zones (project.json app_zones, x y w h) in grey."""
    from PIL import ImageDraw
    im = img.convert("RGBA"); o = Image_new(im.size); d = ImageDraw.Draw(o)
    for z in C.get("app_zones", []):
        d.rectangle([z["x"], z["y"], z["x"] + z["w"] - 1, z["y"] + z["h"] - 1], fill=(150, 150, 150, 70), outline=(190, 190, 190, 255), width=4)
        d.text((z["x"] + 10, z["y"] + 10), z["name"] + (" (estimate)" if z.get("source") == "estimate" else ""), fill=(235, 235, 235, 255))
    z = C["safe_zone"]
    d.rectangle([z["x0"], z["y0"], z["x1"], z["y1"]], outline=(40, 220, 80, 255), width=4)
    b = face.box_at(C, tm, t)
    if b:
        d.rectangle(b, fill=(255, 0, 0, 40), outline=(255, 40, 40, 255), width=4)
        d.text((b[0] + 6, b[1] - 14), "face zone", fill=(255, 90, 90, 255))
    from PIL import Image
    return Image.alpha_composite(im, o).convert("RGB")


def Image_new(size):
    from PIL import Image
    return Image.new("RGBA", size, (0, 0, 0, 0))


def vhash(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-map", "0:v:0", "-c", "copy", "-f", "md5", "-"], capture_output=True, text=True)
    return r.stdout.strip().replace("MD5=", "")


def loud(p):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    sm = r[r.rindex("Summary:"):]
    return float(sm.split("I:")[1].split("LUFS")[0]), float(sm.split("Peak:")[1].split("dBFS")[0])


def run(C, final=None, stills=None):
    P = C["paths"]; f = Path(final) if final else P["final"]; ok = True; tm = json.loads(P["timing_file"].read_text())
    if not f.exists():
        raise SystemExit(f"report: {f} does not exist (run the mux stage, or pass --final PATH)")
    j = json.loads(cfgmod.sh(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-count_frames", "-of", "json", str(f)]).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video"); a = next(s for s in j["streams"] if s["codec_type"] == "audio")
    d = float(j["format"]["duration"]); lo, hi = C.get("duration_range", [15, 30])
    print(f"file      {f}\nsize      {int(j['format']['size'])/1e6:.1f} MB")
    print(f"video     {v['codec_name']} {v['width']}x{v['height']} {v['r_frame_rate']} fps, {v.get('nb_read_frames')} frames")
    print(f"audio     {a['codec_name']} {a['channels']} ch {a['sample_rate']} Hz")
    print(f"duration  {d:.3f} s (timing says {tm['total']}; allowed {lo}-{hi} s)")
    if not lo <= d <= hi:
        ok = False; print("  FAIL: outside the allowed duration range")
    if (v["width"], v["height"]) != (C["video"]["width"], C["video"]["height"]):
        ok = False; print("  FAIL: wrong frame size")
    lufs, tp = loud(f)
    T = C["audio"]
    print(f"loudness  {lufs} LUFS (target {T['target_lufs']}), true peak {tp} dBTP (max {T['max_true_peak_db']})")
    if abs(lufs - T["target_lufs"]) > 1.0 or tp > T["max_true_peak_db"]:
        ok = False; print("  FAIL: loudness out of range")
    print(f"video stream md5  {vhash(f)}")
    lv = P["timing"] / "levels.json"
    if lv.exists():
        L = json.loads(lv.read_text()); want = -float(T["sfx_under_voice_db"])
        print(f"\nSFX vs voice (target {want} dB under the voice peak, music: {L['music']}, limiter: {L['limiter']}, voice gain {L['voice_gain_db']} dB)")
        print(f"{'t(s)':>6} {'kind':<6} {'sfx pk':>8} {'voice pk':>9} {'delta':>7}  label")
        for r in L["effects"]:
            print(f"{r['t']:6.2f} {r['kind']:<6} {r['sfx_peak_dbfs']:6.1f}dB {r['voice_peak_dbfs']:7.1f}dB {r['delta_db']:6.1f}  {r['label']}" + (f"  (dipped {r['dip_ms']} ms)" if r["dip_ms"] else ""))
        ds = [r["delta_db"] for r in L["effects"]]
        print(f"  {len(ds)} effects, delta min {min(ds)} / max {max(ds)} dB; 1-4 kHz energy share {L['sfx_energy_share_1_4khz']}; voice vs mix max error {L['voice_vs_mix_max_error_lsb']} LSB")
        if max(ds) > want + 0.6:
            ok = False; print("  FAIL: an effect is louder than the target")
    ok = safezone(C) and ok
    ok = stills_marked(C, f, d, stills) and ok
    print("\nREPORT:", "PASS" if ok else "FAIL")
    return ok


def safezone(C):
    """Face zone track, then safezone.js (safe box, face zone, captions, graphic-vs-caption). Prints its output; True when it passes."""
    face.write(C)
    print("\nsafe-zone and face-zone check (numeric, every scene every 40 ms, every caption frame):")
    r = subprocess.run(["node", str(cfgmod.ROOT / "scripts/adv/safezone.js"), C["name"]], capture_output=True, text=True, cwd=cfgmod.ROOT)
    print(r.stdout[-4000:] + r.stderr[-500:])
    return r.returncode == 0


def stills_marked(C, f, d, stills=None):
    """Three stills per scene from the final video. Each still has the safe box (green), the face zone (red) and the app zones (grey) drawn on it; clean copies go to <stills>/clean/."""
    from PIL import Image
    P = C["paths"]
    sd = Path(stills) if stills else cfgmod.ROOT / "output" / C["name"] / "stills"
    (sd / "clean").mkdir(parents=True, exist_ok=True)
    sj = P["timing"] / "sfx.json"
    sc = json.loads(sj.read_text()).get("windows") if sj.exists() else None
    wins = [(s, *w) for s, w in (sc or {}).items()] or [("all", 0.0, d)]
    tm = json.loads(P["timing_file"].read_text())
    n = 0
    for sid, t0, t1 in wins:
        for tag, t in (("start", t0 + 0.6), ("mid", (t0 + t1) / 2), ("end", t1 - 0.5)):
            tt = max(0, min(t, d - 0.05))
            clean = sd / "clean" / f"{sid}-{tag}.jpg"
            cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{tt:.3f}", "-i", str(f), "-frames:v", "1", "-q:v", "3", str(clean)])
            draw_marks(Image.open(clean), C, tm, tt).save(sd / f"{sid}-{tag}.jpg", quality=92); n += 1
    print(f"stills: {n} written to {sd} (marked: safe box green, face zone red, app zones grey; clean copies in {sd / 'clean'})")
    return True
