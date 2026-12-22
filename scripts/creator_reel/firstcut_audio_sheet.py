#!/usr/bin/env python3
"""audio-fix-sheet.png: before/after table for all nine clips, plus the spectrum of clips 8 and 9 before and after (speech-free gap and speech)."""
import json, subprocess
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[2]; R = ROOT / "projects/creator-reel-sample/review"; rep = json.loads((R / "audio-fix-report.json").read_text())
CL = ROOT / "projects/creator-reel-sample/assets/avatar-clips"; PRE = {8: "c5cf4ca4", 9: "b98bb671"}; SR = 48000
def pcm(f): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vn", "-af", "pan=mono|c0=0.5*c0+0.5*c1" if str(f).endswith(".mp4") else "anull", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, dtype=np.float32).astype(float)
def spec(x):
    n = 8192; w = np.hanning(n); P = 0; c = 0
    for i in range(0, len(x) - n, n // 2): P = P + np.abs(np.fft.rfft(x[i:i + n] * w)) ** 2; c += 1
    return np.fft.rfftfreq(n, 1 / SR), 10 * np.log10(P / max(c, 1) + 1e-20)
W = {n: json.loads(next((ROOT / ".build/avatar").glob(PRE[n] + "*.json")).read_text())["words"] for n in PRE}
fig = plt.figure(figsize=(17, 15), facecolor="#14161a"); gs = fig.add_gridspec(3, 2, height_ratios=[1.5, 1, 1])
ax = fig.add_subplot(gs[0, :]); ax.axis("off"); ax.set_facecolor("#14161a")
hdr = ["clip", "speed", "dur s", "words/s\nbefore>after", "pitch Hz\n(YIN) b>a", "pitch Hz\n(intake) b>a", "centroid Hz\nb>a", "floor dBFS\nb>a", "50 Hz level dB\nb>a", "100 Hz level dB\nb>a", "LUFS\nb>a", "true peak\nb>a", "gain dB", "notches Hz"]
rows = []
for n in map(str, range(1, 10)):
    a = rep[n]; b, c = a["before"], a["after"]; g = lambda d, k: (d.get(k) or {}).get("level_db", "n/a")
    rows.append([n, a["speed"], a["output_duration_s"], f'{a["words_per_second_before"]} > {a["words_per_second_after"]}', f'{b["pitch_median_hz"]} > {c["pitch_median_hz"]}', f'{b["pitch_median_hz_intake_method"]} > {c["pitch_median_hz_intake_method"]}', f'{b["spectral_centroid_hz"]} > {c["spectral_centroid_hz"]}',
                 f'{b["noise_floor_dbfs"]} > {c["noise_floor_dbfs"]}', f'{g(b,"hz50")} > {g(c,"hz50")}', f'{g(b,"hz100")} > {g(c,"hz100")}', f'{b["lufs"]} > {c["lufs"]}', f'{b["true_peak_dbtp"]} > {c["true_peak_dbtp"]}', a["gain"]["applied_db"], ", ".join(map(str, a["notches_hz"])) or "none"])
t = ax.table(cellText=rows, colLabels=hdr, loc="center", cellLoc="center"); t.auto_set_font_size(False); t.set_fontsize(10); t.scale(1, 2.0)
for (r, c), cell in t.get_celld().items(): cell.set_facecolor("#23262c" if r else "#3a3f48"); cell.set_text_props(color="#eaeaea"); cell.set_edgecolor("#14161a")
ax.set_title("Audio fixes, before > after (processed copies; originals untouched). Gain only, true peak capped at -1.5 dBTP, so loudness stops below -14 LUFS.", color="#ffd60a", fontsize=13)
for j, n in enumerate((8, 9)):
    x0 = pcm(next(CL.glob(PRE[n] + "*.mp4"))); x1 = pcm(ROOT / f".build/firstcut/audio/clip{n}.clean.wav"); a0 = W[n][0]["start"]
    for i, (lab, lo, hi) in enumerate((("gap before the first word", 0.0, a0 - 0.05), ("speech", a0, W[n][-1]["end"]))):
        ax = fig.add_subplot(gs[1 + i, j]); ax.set_facecolor("#1b1e23")
        for x, col, nm in ((x0, "#ff7b72", "before"), (x1, "#56d364", "after")):
            seg = x[int(lo * SR):int(hi * SR)]
            if len(seg) < 8192: seg = np.pad(seg, (0, 8192 - len(seg)))
            f, d = spec(seg); m = (f > 20) & (f < 4000); ax.plot(f[m], d[m], color=col, lw=1.1, label=nm)
        ax.set_xscale("log"); ax.set_xlim(20, 4000); ax.set_title(f"clip {n}: {lab}", color="#eaeaea"); ax.tick_params(colors="#bbb"); ax.set_xlabel("Hz", color="#bbb"); ax.set_ylabel("dB", color="#bbb")
        for hz in (50, 100): ax.axvline(hz, color="#8b949e", lw=0.6, ls="--")
        ax.legend(facecolor="#23262c", labelcolor="#eaeaea")
fig.tight_layout(); fig.savefig(R / "audio-fix-sheet.png", dpi=80, facecolor=fig.get_facecolor())
