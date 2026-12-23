#!/usr/bin/env python3
"""Avatar intake, audio and text part (measure only): transcript diff, timing, pauses, loudness, noise floor, hum/music in the gaps, pitch and spectral centroid.
Reads the clips in projects/creator-reel-sample/assets/avatar-clips (never modified) and Whisper results in .build/avatar/*.json. Prints JSON."""
import json, re, subprocess, difflib, sys, wave
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; CL = ROOT / "projects/creator-reel-sample/assets/avatar-clips"; B = ROOT / ".build/avatar"
EXP = {
 1: ("Every line I say gets a real picture on the screen, so you never just hear it.", 6.8, "ea1a4b72"),
 2: ("I brainstorm the plan with Claude. Claude writes the prompts for Claude Code.", 5.6, "ac4ef5af"),
 3: ("I check the result and approve it.", 3.1, "f0874a92"),
 4: ("Say three agents research, and you see three agents actually going off to research.", 5.7, "3a1df545"),
 5: ("Here are three rules. One: real screens, big and readable. Never tiny, never cut off.", 6.7, "7653202a"),
 6: ("Two: a few things at a time, in set spots around my face.", 4.9, "fc6d11ce"),
 7: ("Three: calm and sharp. Soft pops, moving cards, the right meme at the right moment.", 6.1, "9b254350"),
 8: ("I do it with code in a repo. Change a line, run one command, get the new cut.", 7.2, "c5cf4ca4"),
 9: ("Want ads like this? Contact me directly by email or WhatsApp, or check my portfolio.", 6.1, "b98bb671"),
}
NUM = {"1": "one", "2": "two", "3": "three", "one": "one", "two": "two", "three": "three"}
def toks(s): return [NUM.get(w, w) for w in re.findall(r"[a-z0-9']+", s.lower())]
def path(pre): return next(CL.glob(pre + "*.mp4"))
def pcm(f, ar=48000):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vn", "-ac", "1", "-ar", str(ar), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64)
def rms_db(x): return float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)) if len(x) else None
def ebur(f):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(f), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    s = r[r.rindex("Summary:"):]
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+)", s).group(1))
    return dict(integrated_lufs=g("I"), loudness_range_lu=g("LRA"), true_peak_dbtp=g("Peak"))
def pitch_track(x, sr=16000, fmin=70, fmax=300):
    n = int(0.04 * sr); hop = int(0.01 * sr); f0 = []; cen = []
    freqs = np.fft.rfftfreq(1024, 1 / sr)
    for i in range(0, len(x) - n, hop):
        fr = x[i:i + n] * np.hanning(n)
        if np.sqrt(np.mean(fr ** 2)) < 0.01: continue
        ac = np.correlate(fr, fr, "full")[n - 1:]; ac /= ac[0] + 1e-12
        lo, hi = int(sr / fmax), int(sr / fmin)
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.45: f0.append(sr / k)
        sp = np.abs(np.fft.rfft(fr, 1024)); cen.append(float((freqs * sp).sum() / (sp.sum() + 1e-12)))
    return f0, cen
def hum_check(seg, sr=48000):
    if len(seg) < sr * 0.15: return dict(seconds=round(len(seg) / sr, 3), note="too short to analyse")
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2; fr = np.fft.rfftfreq(len(seg), 1 / sr)
    db = 10 * np.log10(sp + 1e-20); m = (fr > 40) & (fr < 4000); d = db[m]; ff = fr[m]
    med = np.array([np.median(d[max(0, i - 40):i + 40]) for i in range(0, len(d))])
    prom = d - med; i = int(np.argmax(prom))
    low = float(10 * np.log10(sp[(fr > 20) & (fr < 120)].sum() / (sp.sum() + 1e-20)))
    return dict(seconds=round(len(seg) / sr, 3), strongest_tonal_peak_hz=round(float(ff[i]), 1), peak_above_neighbours_db=round(float(prom[i]), 1), share_below_120hz_db=round(low, 1))
out = {}
for n, (txt, endexp, pre) in EXP.items():
    f = path(pre); W = json.loads((B / (f.stem + ".json")).read_text()); words = W["words"]
    ex, got = toks(txt), toks(" ".join(w["word"] for w in words))
    sm = difflib.SequenceMatcher(a=ex, b=got); diffs = []
    for op, a0, a1, b0, b1 in sm.get_opcodes():
        if op != "equal": diffs.append(dict(kind={"replace": "wrong word", "delete": "missing word", "insert": "extra word"}[op], expected=" ".join(ex[a0:a1]), heard=" ".join(got[b0:b1])))
    st, en = words[0]["start"], words[-1]["end"]
    pauses = [dict(after=words[i]["word"], from_s=round(words[i]["end"], 2), to_s=round(words[i + 1]["start"], 2), seconds=round(words[i + 1]["start"] - words[i]["end"], 2)) for i in range(len(words) - 1) if words[i + 1]["start"] - words[i]["end"] > 0.5]
    x = pcm(f); sr = 48000; dur = len(x) / sr
    pre_seg, post_seg = x[:int(max(0, st - 0.05) * sr)], x[int((en + 0.08) * sr):]
    xs = pcm(f, 16000); a, b = int(st * 16000), int(en * 16000); f0, cen = pitch_track(xs[a:b])
    out[n] = dict(file=f.name, size_mb=round(f.stat().st_size / 1e6, 2), duration_s=round(dur, 3),
      expected_text=txt, heard_text=" ".join(w["word"] for w in words).strip(), word_count_expected=len(ex), word_count_heard=len(got), differences=diffs,
      first_word_start_s=round(st, 2), last_word_end_s=round(en, 2), expected_end_s=endexp, gap_to_expected_end_s=round(en - endexp, 2), words_per_second=round(len(got) / (en - st), 2),
      pauses_over_0_5s=pauses, loudness=ebur(f),
      silence_before_s=round(len(pre_seg) / sr, 2), silence_after_s=round(len(post_seg) / sr, 2), noise_floor_before_dbfs=None if len(pre_seg) < 480 else round(rms_db(pre_seg), 1), noise_floor_after_dbfs=None if len(post_seg) < 480 else round(rms_db(post_seg), 1),
      hum_before=hum_check(pre_seg), hum_after=hum_check(post_seg),
      pitch_median_hz=round(float(np.median(f0)), 1), pitch_voiced_frames=len(f0), spectral_centroid_hz=round(float(np.median(cen)), 0), speaking_rate_wps=round(len(got) / (en - st), 2))
print(json.dumps(out, indent=1))
