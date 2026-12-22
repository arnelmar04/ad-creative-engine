#!/usr/bin/env python3
"""First cut, audio: processed copies of the avatar audio (originals never touched). Per clip: high-pass 60 Hz, narrow notches at measured tonal peaks in the gaps,
light noise reduction (max 6 dB), clip 9 pitch to the median of the other clips (formant preserved), clip 4 gentle shelf, trim to 0.15 s before / 0.25 s after the speech,
time-stretch clips 1 and 5, then gain only. Writes .build/firstcut/audio/clipN.wav, projects/creator-reel-sample/review/audio-fix-report.json and audio-fix-sheet.png."""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; B = ROOT / ".build/avatar"; O = ROOT / ".build/firstcut/audio"; O.mkdir(parents=True, exist_ok=True); R = ROOT / "projects/creator-reel-sample/review"
CL = ROOT / "projects/creator-reel-sample/assets/avatar-clips"
PRE = {1: "ea1a4b72", 2: "ac4ef5af", 3: "f0874a92", 4: "3a1df545", 5: "7653202a", 6: "fc6d11ce", 7: "9b254350", 8: "c5cf4ca4", 9: "b98bb671"}
SPEED = {1: 0.86, 5: 1.15}; LEAD, TAIL = 0.15, 0.25; TARGET_LUFS, TP_MAX = -14.0, -1.5
SR = 48000
def run(a): r = subprocess.run(a, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-800:]; return r
def pcm(f, ar=SR, pan=None):
    pan = str(f).endswith(".mp4") if pan is None else pan   # stereo originals are mixed down equally; our own wav files are already mono
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vn", "-af", "pan=mono|c0=0.5*c0+0.5*c1" if pan else "anull", "-ac", "1", "-ar", str(ar), "-f", "f32le", "-"], capture_output=True).stdout, dtype=np.float32).astype(np.float64)
def rms_db(x): return float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)) if len(x) else None
def ebur(f, mono=True):
    s = run(["ffmpeg", "-nostats", "-i", str(f), "-vn", "-af", ("pan=mono|c0=0.5*c0+0.5*c1," if mono else "") + "ebur128=peak=true", "-f", "null", "-"]).stderr; s = s[s.rindex("Summary:"):]
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+)", s).group(1)); return g("I"), g("Peak")
def pitch_cent(x, sr=16000):
    n = int(0.04 * sr); hop = int(0.01 * sr); f0 = []; cen = []; fr_ = np.fft.rfftfreq(1024, 1 / sr)
    for i in range(0, len(x) - n, hop):
        fr = x[i:i + n] * np.hanning(n)
        if np.sqrt(np.mean(fr ** 2)) < 0.01: continue
        ac = np.correlate(fr, fr, "full")[n - 1:]; ac /= ac[0] + 1e-12; lo, hi = int(sr / 300), int(sr / 70); k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.45: f0.append(sr / k)
        sp = np.abs(np.fft.rfft(fr, 1024)); cen.append(float((fr_ * sp).sum() / (sp.sum() + 1e-12)))
    return float(np.median(f0)), float(np.median(cen))
def hps_pitch(x, sr=16000):   # name kept; this is YIN (cumulative mean normalised difference, parabolic interpolation)
    X = np.fft.rfft(x); fq = np.fft.rfftfreq(len(x), 1 / sr); X[(fq < 80) | (fq > 800)] = 0; x = np.fft.irfft(X, len(x))   # same band-pass before and after, so the two are comparable
    n = int(0.05 * sr); hop = int(0.01 * sr); lo, hi = int(sr / 250), int(sr / 70); out = []
    for i in range(0, len(x) - n - hi, hop):
        w = x[i:i + n + hi]
        if np.sqrt(np.mean(w[:n] ** 2)) < 0.02: continue
        d = np.array([np.sum((w[:n] - w[t:t + n]) ** 2) for t in range(hi + 1)]); cm = np.cumsum(d[1:]); dn = np.ones(hi + 1); dn[1:] = d[1:] * np.arange(1, hi + 1) / (cm + 1e-12)
        t = lo + int(np.argmin(dn[lo:hi]))
        if dn[t] < 0.1:
            if 1 < t < hi: a_, b_, c_ = dn[t - 1], dn[t], dn[t + 1]; t = t + 0.5 * (a_ - c_) / (a_ - 2 * b_ + c_ + 1e-12)
            out.append(sr / t)
    return float(np.median(out))
def welch(seg, seglen=0.1):
    n = int(seglen * SR); hop = n // 2; w = np.hanning(n); P = 0; c = 0
    for i in range(0, len(seg) - n + 1, hop): P = P + np.abs(np.fft.rfft(seg[i:i + n] * w, 8 * n)) ** 2; c += 1
    return np.fft.rfftfreq(8 * n, 1 / SR), 10 * np.log10(P / max(c, 1) + 1e-20), c
def tonal_peaks(seg):
    """tonal peaks in a silent stretch: averaged spectrum, each peak against the median of its neighbourhood (+-150 Hz); also the levels at 50 and 100 Hz"""
    if len(seg) < int(0.3 * SR): return None
    f, d, c = welch(seg); m = (f >= 30) & (f <= 3000); fm, dm = f[m], d[m]; df = fm[1] - fm[0]; w = int(150 / df)
    med = np.array([np.median(dm[max(0, i - w):i + w]) for i in range(len(dm))]); prom = dm - med; pk = []
    for i in range(1, len(dm) - 1):
        if prom[i] >= 10 and dm[i] >= dm[i - 1] and dm[i] >= dm[i + 1] and not (105 <= fm[i] <= 135): pk.append(dict(hz=round(float(fm[i]), 1), above_neighbours_db=round(float(prom[i]), 1)))
    pk = sorted(pk, key=lambda p: -p["above_neighbours_db"])
    lev = lambda hz: (lambda j: dict(level_db=round(float(dm[j]), 1), above_neighbours_db=round(float(prom[j]), 1)))(int(np.argmin(np.abs(fm - hz)) if True else 0))
    near = lambda hz: (lambda mk: (lambda j: dict(level_db=round(float(dm[mk][j]), 1), above_neighbours_db=round(float(prom[mk][j]), 1)))(int(np.argmax(dm[mk]))))((fm > hz - 4) & (fm < hz + 4))
    return dict(averages=c, peaks=pk[:6], hz50=near(50), hz100=near(100))
def measure(x, first, last):
    """x mono 48k; first/last = speech start/end in this audio"""
    pre = x[:int(max(0, first - 0.05) * SR)]; post = x[int((last + 0.08) * SR):]
    return dict(noise_floor_dbfs=round(rms_db(pre), 1), noise_floor_after_speech_dbfs=None if len(post) < 480 else round(rms_db(post), 1), gap_s=round(len(pre) / SR, 2), tonal=tonal_peaks(pre), tonal_after=tonal_peaks(post))
def _unused(x, a, b):
    f0, cen = pitch_cent(pcm_to16(x)[int(a * 16000):int(b * 16000)]); return f0, cen
def pcm_to16(x): return x[::3]
def main():
    EXP = json.loads((B / "audio.json").read_text()); rep = {}; W = {}
    for n, pre in PRE.items():
        f = next(CL.glob(pre + "*.mp4")); words = json.loads((B / (f.stem + ".json")).read_text())["words"]; W[n] = words
    f0s = {n: hps_pitch(pcm(next(CL.glob(PRE[n] + "*.mp4")), 16000)[int(W[n][0]["start"] * 16000):int(W[n][-1]["end"] * 16000)]) for n in PRE}; target_f0 = float(np.median([v for k, v in f0s.items() if k != 9])); cen_t = float(np.median([EXP[str(n)]["spectral_centroid_hz"] for n in PRE]))
    ia_t = float(np.median([EXP[str(k)]['pitch_median_hz'] for k in PRE if k != 9]))   # the intake (autocorrelation) pitch, the numbers Arnel saw: 116.8 Hz, so -1.6 semitones for clip 9
    for n, pre in PRE.items():
        f = next(CL.glob(pre + "*.mp4")); words = W[n]; a0, b0 = words[0]["start"], words[-1]["end"]; x = pcm(f); dur = len(x) / SR
        before = measure(x, a0, b0); i0, p0 = ebur(f, False); f0b = f0s[n]; cb = pitch_cent(pcm(f, 16000)[int(a0 * 16000):int(b0 * 16000)])[1]
        fl = before["noise_floor_dbfs"]; allpk = (before["tonal"] or {}).get("peaks", []); notches = [p["hz"] for p in allpk if p["hz"] < 100 or p["hz"] > 260][:4]; skipped = [p for p in allpk if p["hz"] not in notches]
        chain = ["pan=mono|c0=0.5*c0+0.5*c1", "highpass=f=60:poles=2"] + [f"bandreject=f={hz}:width_type=q:w=30" for hz in notches] + [f"afftdn=nr=6:nf={int(max(-80, min(-20, round(fl))))}:nt=w"]
        if n == 9: ratio = ia_t / EXP['9']['pitch_median_hz']; chain.append(f"rubberband=pitch={ratio:.5f}:tempo=1:formant=preserved:transients=smooth")
        if n == 4: chain.append("highshelf=f=3000:g=-3")
        clean = O / f"clip{n}.clean.wav"; run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-vn", "-ar", str(SR), "-af", ",".join(chain), "-c:a", "pcm_f32le", str(clean)])
        xc = pcm(clean); after = measure(xc, a0, b0); xa = pcm(clean, 16000)[int(a0 * 16000):int(b0 * 16000)]; f0a = hps_pitch(xa); fa2, ca = pitch_cent(xa)
        import math
        ss = math.floor(max(0.0, a0 - LEAD) * 24) / 24; to = min(dur, b0 + TAIL); sp = SPEED.get(n, 1.0); NF = round((to - ss) / sp * 30)   # cut on a source frame (24 fps), output is a whole number of 30 fps frames
        fin = O / f"clip{n}.wav"; aft = f"atrim=start={ss:.4f}:end={to:.4f},asetpts=PTS-STARTPTS" + (f",rubberband=tempo={sp}:pitch=1:formant=preserved:transients=smooth" if sp != 1 else "") + f",apad=whole_dur={NF / 30:.5f},atrim=end={NF / 30:.5f},pan=stereo|c0=c0|c1=c0"
        tmp = O / f"clip{n}.nogain.wav"; run(["ffmpeg", "-v", "error", "-y", "-i", str(clean), "-af", aft, "-c:a", "pcm_f32le", str(tmp)])  # stereo (dual mono) from here on, so loudness is the real delivered loudness
        i1, p1 = ebur(tmp); gain_loud = TARGET_LUFS - i1; gain_peak = TP_MAX - p1; gain = min(gain_loud, gain_peak)
        run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", f"volume={gain:.3f}dB", "-c:a", "pcm_f32le", str(fin)]); i2, p2 = ebur(fin); xf = pcm(fin)
        nwords = len(words); sdur = (b0 - a0) / sp
        rep[n] = dict(file=f.name, trim=dict(start_s=round(ss, 3), end_s=round(to, 3), lead_before_first_word_s=round(a0 - ss, 3), tail_after_last_word_s=round(to - b0, 3), tail_available_s=round(dur - b0, 3), note="tail is shorter than 0.25 s because the file ends" if to - b0 < TAIL - 0.01 else None),
            speed=sp, output_frames_30fps=NF, output_duration_s=round(len(xf) / SR, 4), speech_s_after=round(sdur, 3), words_per_second_before=round(nwords / (b0 - a0), 2), words_per_second_after=round(nwords / sdur, 2),
            skipped_peaks_in_voice_range_100_260hz=skipped, filters=chain + ([f"trim+tempo {sp}"] if sp != 1 else []), notches_hz=notches,
            before=dict(pitch_median_hz=round(f0b, 1), pitch_median_hz_intake_method=EXP[str(n)]['pitch_median_hz'], spectral_centroid_hz=round(cb), noise_floor_dbfs=before["noise_floor_dbfs"], lufs=i0, true_peak_dbtp=p0, hz50=(before["tonal"] or {}).get("hz50"), hz100=(before["tonal"] or {}).get("hz100"), tonal_peaks=(before["tonal"] or {}).get("peaks")),
            after=dict(pitch_median_hz=round(f0a, 1), pitch_median_hz_intake_method=round(fa2, 1), spectral_centroid_hz=round(ca), noise_floor_dbfs=after["noise_floor_dbfs"], hz50=(after["tonal"] or {}).get("hz50"), hz100=(after["tonal"] or {}).get("hz100"), tonal_peaks=(after["tonal"] or {}).get("peaks"), lufs=i2, true_peak_dbtp=p2),
            gain=dict(applied_db=round(gain, 2), needed_for_target_db=round(gain_loud, 2), allowed_by_true_peak_db=round(gain_peak, 2), limited_by="true peak (-1.5 dBTP, no limiter used)" if gain_peak < gain_loud else "target loudness"))
        print(n, notches, round(i2, 1), round(p2, 1), round(gain_loud, 1), round(gain_peak, 1), file=sys.stderr)
    # voice after
    allp = [rep[n]["after"]["pitch_median_hz_intake_method"] for n in rep]; allc = [rep[n]["after"]["spectral_centroid_hz"] for n in rep]
    rep["summary"] = dict(target_pitch_hz_intake_method=round(ia_t, 1), target_pitch_hz_yin_method=round(target_f0, 1), pitch_after_spread_pct_intake_method=round(100 * (max(allp) - min(allp)) / np.median(allp), 1), centroid_after_spread_pct=round(100 * (max(allc) - min(allc)) / np.median(allc), 1),
        pitch_shift_clip9_semitones=round(12 * np.log2(ia_t / EXP['9']['pitch_median_hz']), 2), loudness_note="gain only; clips are peak-limited, so the voice cannot reach -14 LUFS without a limiter or compressor (not used)",
        sfx_rule="sound effects peak at least 16 dB under the voice peak (voice true peak is at most -1.5 dBTP, so effects peak at -17.5 dBTP or lower)")
    (R / "audio-fix-report.json").write_text(json.dumps(rep, indent=1)); print(json.dumps(rep["summary"]))
main()
