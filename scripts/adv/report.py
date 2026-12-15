"""report: durations, loudness, SFX-to-voice table, numeric safe-zone check, stills. Exit code 1 if a hard check fails."""
import json
import subprocess
from pathlib import Path

from . import cfgmod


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
    if (v["width"], v["height"]) != (C["format"]["width"], C["format"]["height"]):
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
    print("\nsafe-zone check (numeric, every scene, every 40 ms):")
    r = subprocess.run(["node", str(cfgmod.ROOT / "scripts/adv/safezone.js"), C["name"]], capture_output=True, text=True, cwd=cfgmod.ROOT)
    print(r.stdout[-2500:] + r.stderr[-500:])
    if r.returncode:
        ok = False
    sd = Path(stills) if stills else cfgmod.ROOT / "output" / C["name"] / "stills"
    sd.mkdir(parents=True, exist_ok=True)
    sj = P["timing"] / "sfx.json"
    sc = json.loads(sj.read_text()).get("windows") if sj.exists() else None
    wins = [(s, *w) for s, w in (sc or {}).items()] or [("all", 0.0, d)]
    n = 0
    for sid, t0, t1 in wins:
        for tag, t in (("start", t0 + 0.6), ("mid", (t0 + t1) / 2), ("end", t1 - 0.5)):
            cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, min(t, d - 0.05)):.3f}", "-i", str(f), "-frames:v", "1", "-q:v", "3", str(sd / f"{sid}-{tag}.jpg")]); n += 1
    print(f"stills: {n} written to {sd}")
    print("\nREPORT:", "PASS" if ok else "FAIL")
    return ok
