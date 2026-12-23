#!/usr/bin/env python3
"""v4 audio mix: processed voice clips placed on the timeline (gain only per clip), soft sound effects tied to the graphics, then a light limiter on the FINAL MIX ONLY
(max 4 dB gain reduction, true peak at most -1.5 dBTP). Writes .build/v4/mix.wav and review/v4-audio-mix-report.json."""
import json, re, subprocess, wave
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
import numpy as np
ROOT = Path(__file__).resolve().parents[3]; O = ROOT / ".build/v4"; R = REVIEW; P = WORK
SR = 48000; V4 = json.loads((P / "v4.json").read_text()); TT = V4["T"]; T = json.loads((R / "v4-timeline.json").read_text())
def readw(f):
    with wave.open(str(f)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768; return x.reshape(-1, w.getnchannels()).mean(1)
def readf(f):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True).stdout; return np.frombuffer(r, np.float32).reshape(-1, 2).astype(float)
def wr(f, x):
    d = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(f), "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
def ebur(f):
    s = subprocess.run(["ffmpeg", "-nostats", "-i", str(f), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; s = s[s.rindex("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", s).group(1)), float(re.search(r"LRA:\s+(-?[\d.]+) LU", s).group(1))
db = lambda v: 20 * np.log10(max(v, 1e-9))
total = T["total_s"]; N = int(round(total * SR))
# voice: each clip at the same loudness (gain only), summed on the timeline
clips = {c["clip"]: c for c in T["clips"]}; raw = {}; lufs = {}
for n in clips:
    f = O / f"audio/clip{n}.nogain.wav"; raw[n] = readf(f); lufs[n] = ebur(f)[0]
def voice(lt):
    v = np.zeros((N, 2))
    for n, c in clips.items():
        g = 10 ** ((lt - lufs[n]) / 20); a = int(round(c["start"] * SR)); x = raw[n] * g; v[a:a + len(x)] += x[:N - a]
    return v
# sound effects: the sounds and every placement (time, kind, label, db) come from plan.json
SFX = PLAN["sfx"]; snd = {k: readw(ROOT / SFX["sounds_dir"] / f"{k}.wav") for k in SFX["kinds"]}
ev = [dict(e) for e in SFX["events"]]
ev.sort(key=lambda e: e["t"]); sfx = np.zeros((N, 2))
for e in ev:
    x = snd[e["kind"]] * 10 ** (e["db"] / 20); a = int(round(e["t"] * SR)); sfx[a:a + len(x), :] += x[:N - a, None]
M = PLAN["mix"]; LIM = 10 ** (M["limit_dbfs"] / 20); best = None; tmp_ = O / "mix-try.wav"
for lt in np.arange(M["voice_scan_lufs"][0], M["voice_scan_lufs"][1], M["voice_scan_lufs"][2]):     # the voice level whose limited final mix is closest to -16 LUFS, with at most 4 dB of gain reduction
    v = voice(lt); mix = v + sfx; pk = np.max(np.abs(mix)); gr = max(0.0, db(pk) - db(LIM))
    if gr > M["max_reduction_db"]: continue
    wr(tmp_, mix); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp_), "-af", f"alimiter=limit={LIM:.5f}:attack={M["attack_ms"]}:release={M["release_ms"]}:level=0", "-c:a", "pcm_s16le", str(O / "mix-try2.wav")], check=True)
    I_ = ebur(O / "mix-try2.wav")[0]
    if best is None or abs(I_ - M["target_lufs"]) < abs(best[2] - M["target_lufs"]): best = (lt, gr, I_)
lt, gr = best[0], best[1]; v = voice(lt); mix = v + sfx; pre = O / "mix-prelimit.wav"; wr(pre, mix)
out = O / "mix.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(pre), "-af", f"alimiter=limit={LIM:.5f}:attack={M["attack_ms"]}:release={M["release_ms"]}:level=0", "-c:a", "pcm_s16le", str(out)], check=True)
percl = {}
for n in clips:
    g = lt - lufs[n]; tmpf = O / f"audio/clip{n}.gain.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(O / f"audio/clip{n}.nogain.wav"), "-af", f"volume={g:.3f}dB", "-c:a", "pcm_f32le", str(tmpf)], check=True)
    i2, p2, _ = ebur(tmpf); orig = json.loads((R / "v4-cuts-report.json").read_text())[str(n)]
    percl[str(n)] = dict(gain_db=round(g, 2), lufs_before=orig["original_lufs"], lufs_before_trimmed=round(lufs[n], 2), lufs_after_gain=round(i2, 2), true_peak_before_dbtp=orig["original_true_peak_dbtp"], true_peak_after_gain_dbtp=round(p2, 2)); tmpf.unlink()
y = readf(out); I, TP, LRA = ebur(out); I0, TP0, _ = ebur(pre); vpk = db(np.max(np.abs(v)))
peaks = {k: round(db(np.max(np.abs(snd[k]))), 2) for k in snd}
act = np.flatnonzero(np.abs(y).max(1) > 10 ** (-60 / 20)); lead = act[0] / SR; tail = (N - act[-1]) / SR
rep = dict(final_mix=dict(integrated_lufs=I, true_peak_dbtp=TP, lra_lu=LRA, duration_s=round(len(y) / SR, 3), silence_at_start_s=round(lead, 3), silence_at_end_s=round(tail, 3)),
  limiter=dict(where="final mix only", limit_dbfs=-2.0, max_gain_reduction_db=round(gr, 2), rule_max_db=4.0, lufs_before_limiter=I0, true_peak_before_limiter_dbtp=TP0, voice_alone_peak_dbfs=round(vpk, 2)),
  target_lufs=-16.0, reached_lufs=I, why_not_16=None if I >= -16.2 else "the 4 dB gain-reduction cap: the voice peaks 14.8 to 17 dB above its loudness, so a louder voice needs more than 4 dB of limiting",
  voice=dict(source="original audio, trim only (no stretch, no pitch shift, no shelf, no notches, no high-pass, no noise reduction)", clip_loudness_lufs_each=round(lt, 2), per_clip=percl, note="gain only per clip so all nine clips sit at the same loudness; no compression, no limiter on the voice; the true peaks after gain are before the final-mix limiter"),
  sfx_peaks_dbfs=peaks, sfx_peak_minus_voice_peak_db={k: round(peaks[k] - vpk, 2) for k in peaks}, sfx_rule="at least 16 dB under the voice peaks", sfx_ok=all(peaks[k] - vpk <= -16 for k in peaks), events=len(ev),
event_list=ev)
(R / "v4-audio-mix-report.json").write_text(json.dumps(rep, indent=1)); print(json.dumps({k: v for k, v in rep.items() if k != "event_list"}, indent=1))
