#!/usr/bin/env python3
"""Per-line numbers for voice previews: pitch (median f0, Hz), speaking speed (words per second over the whole clip), LUFS, true peak. Flags outliers.
usage: voice_report.py <lines.txt> <wav> [<wav> ...]  (wav names line-NN-<character>.wav) | analyses only, never changes audio."""
import re, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf


def f0(x, sr):
    hop, w, out = int(sr * 0.01), int(sr * 0.04), []
    for i in range(0, len(x) - w * 2, hop):
        s = x[i:i + w * 2]
        if np.sqrt((s ** 2).mean()) < 0.02: continue
        s = s - s.mean(); ac = np.correlate(s, s, "full")[len(s) - 1:]; lo, hi = int(sr / 400), int(sr / 60); k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.45 * ac[0]: out.append(sr / k)
    return (float(np.median(out)), len(out)) if out else (float("nan"), 0)


def lufs(f):
    s = subprocess.run(["ffmpeg", "-nostats", "-i", str(f), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; s = s[s.rindex("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", s).group(1))


def analyse(wavs, texts):
    rows = []
    for f in wavs:
        f = Path(f); n = int(re.search(r"line-(\d+)", f.name).group(1)); who = f.stem.split("-")[-1]
        x, sr = sf.read(str(f), dtype="float32"); x = x if x.ndim == 1 else x.mean(1); d = len(x) / sr; p, c = f0(x[:int(sr * 8)], sr); I, tp = lufs(f)
        rows.append(dict(line=n, who=who, dur=round(d, 2), pitch_hz=round(p), voiced=c, wps=round(len(texts[n].split()) / d, 2), lufs=I, tp=tp))
    return rows


def flag(rows, tol=0.2):
    """Outliers within each character: pitch or speed more than 20% from that character's median, loudness more than 3 LU from the median."""
    out = {}
    for who in {r["who"] for r in rows}:
        rs = [r for r in rows if r["who"] == who]; mp = np.median([r["pitch_hz"] for r in rs if r["voiced"] > 8]); mw = np.median([r["wps"] for r in rs]); ml = np.median([r["lufs"] for r in rs])
        for r in rs:
            r["flags"] = [k for k, bad in (("pitch", r["voiced"] > 8 and abs(r["pitch_hz"] / mp - 1) > tol), ("speed", abs(r["wps"] / mw - 1) > tol), ("loudness", abs(r["lufs"] - ml) > 3)) if bad]
        out[who] = dict(median_pitch_hz=round(float(mp)), median_wps=round(float(mw), 2), median_lufs=round(float(ml), 1))
    return out


def table(rows, med):
    print("line who    dur   pitch Hz  words/s  LUFS   TP dBTP  flags")
    for r in sorted(rows, key=lambda r: r["line"]): print(f"{r['line']:>4} {r['who']:<6} {r['dur']:>5} {r['pitch_hz']:>8} {r['wps']:>8} {r['lufs']:>6} {r['tp']:>8}  {','.join(r['flags'])}")
    for w, m in med.items(): print(f"median {w}: {m['median_pitch_hz']} Hz, {m['median_wps']} words/s, {m['median_lufs']} LUFS")


if __name__ == "__main__":
    texts = {n: re.sub(r"^[A-Za-z ]+:\s*", "", l) for n, l in enumerate([l for l in Path(sys.argv[1]).read_text().splitlines() if l.strip()], 1)}
    rows = analyse(sys.argv[2:], texts); med = flag(rows); table(rows, med)
