#!/usr/bin/env python3
"""Soft pop, click and typing tick, synthesised with numpy (no samples, no downloads), and the 6 s test mix.
usage: sounds.py make <sounds_dir>            writes pop.wav click.wav tick.wav, prints peak (dBTP) and RMS per sound
       sounds.py mix  <sounds_dir> <events.json> <mix.wav>   mixes the events, prints LUFS and true peak of the mix"""
import json, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
CFG = json.loads((ROOT / "projects/creator-reel-sample/style.json").read_text())
SR = CFG["sounds"]["sample_rate"]

def bandpass(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.clip((f - lo) / (lo * 0.3 + 1), 0, 1) * np.clip((hi - f) / (hi * 0.3 + 1) + 1, 0, 1)
    return np.fft.irfft(X * m, len(x))

def norm_peak(x, db):
    return x / np.max(np.abs(x)) * 10 ** (db / 20)

def pop():
    n = int(0.18 * SR); t = np.arange(n) / SR
    f = 300 + 330 * np.exp(-t / 0.022)
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.minimum(1, t / 0.004) * np.exp(-t / 0.035)
    return (np.sin(ph) + 0.2 * np.sin(2 * ph)) * env

def click():
    n = int(0.06 * SR); t = np.arange(n) / SR; r = np.random.default_rng(3)
    noise = bandpass(r.standard_normal(n), 1500, 4000)
    return (noise * np.exp(-t / 0.004) + 0.5 * np.sin(2 * np.pi * 2200 * t) * np.exp(-t / 0.009)) * np.minimum(1, t / 0.0006)

def tick():
    n = int(0.045 * SR); t = np.arange(n) / SR; r = np.random.default_rng(8)
    noise = bandpass(r.standard_normal(n), 2000, 4000)
    return (noise * np.exp(-t / 0.0025) + 0.45 * np.sin(2 * np.pi * 700 * t) * np.exp(-t / 0.006)) * np.minimum(1, t / 0.0005)

def whoosh():
    """light rising whoosh: band-passed noise, centre sweeping 500 to 2600 Hz, soft in and out (plays just before the pop of a logo)"""
    n = int(0.32 * SR); t = np.arange(n) / SR; r = np.random.default_rng(21); x = np.zeros(n); noise = r.standard_normal(n)
    for k, f in enumerate(np.geomspace(500, 2600, 8)):
        a, b = int(k * n / 8), int((k + 2) * n / 8); seg = noise[a:b]; x[a:b] += bandpass(seg, f * 0.7, f * 1.4) * np.hanning(len(seg))
    return x * np.sin(np.pi * t / 0.32) ** 1.5

def write(path, x, ch=1):
    d = (np.clip(x, -1, 1) * 32767).astype("<i2")
    if ch == 2: d = np.repeat(d[:, None], 2, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())

def read(path):
    with wave.open(str(path)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float)[::w.getnchannels()] / 32768

def ebur(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    s = r[r.rindex("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", s).group(1))

def db(x):
    return 20 * np.log10(max(x, 1e-9))

if sys.argv[1] == "make":
    d = Path(sys.argv[2]); d.mkdir(parents=True, exist_ok=True); S = CFG["sounds"]; out = {}
    for name, fn in (("pop", pop), ("click", click), ("tick", tick), ("whoosh", whoosh)):
        x = norm_peak(fn(), S["design_peak_dbfs"] + S[name]["gain_db"]); write(d / f"{name}.wav", x)
        _, tp = ebur(d / f"{name}.wav")
        out[name] = dict(duration_ms=round(len(x) / SR * 1000), sample_peak_dbfs=round(db(np.max(np.abs(x))), 2), true_peak_dbtp=tp,
                         rms_dbfs_whole_file=round(db(np.sqrt(np.mean(x ** 2))), 2),
                         rms_dbfs_first_50ms=round(db(np.sqrt(np.mean(x[:int(.05 * SR)] ** 2))), 2))
    print(json.dumps(out, indent=1))
else:
    d = Path(sys.argv[2]); ev = json.loads(Path(sys.argv[3]).read_text()); dur = ev["duration"]
    buf = np.zeros(int(dur * SR)); wavs = {k: read(d / f"{k}.wav") for k in ("pop", "click", "tick", "whoosh")}
    for e in ev["events"]:
        x = wavs[e["kind"]] * 10 ** (e.get("db", 0) / 20); i = int(round(e["t"] * SR)); buf[i:i + len(x)] += x[:len(buf) - i]
    write(Path(sys.argv[4]), buf, 2)
    lufs, tp = ebur(Path(sys.argv[4]))
    print(json.dumps(dict(events=len(ev["events"]), duration_s=dur, mix_lufs_integrated=lufs, mix_true_peak_dbtp=tp,
                          mix_sample_peak_dbfs=round(db(np.max(np.abs(buf))), 2), mix_rms_dbfs=round(db(np.sqrt(np.mean(buf ** 2))), 2)), indent=1))
