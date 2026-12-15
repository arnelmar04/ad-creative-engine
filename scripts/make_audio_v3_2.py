#!/usr/bin/env python3
"""v3.2 audio-only fix: effects 21 dB under the voice peak, voice gain exactly 0 dB, no limiter.

    python3 -I scripts/make_audio_v3.2.py <voice.wav> <out_dir>

Reuses the effect synthesis of make_audio_v3.py (same events, timing, 1-4 kHz character). Each effect is first set to
21 dB under the voice peak around it; if it would push the summed peak over PEAK_CAP it is lowered in 0.5 dB steps
(never raised), so the voice is never limited. No music. Writes mix-final.wav (dual mono) and levels-v3-2.json.
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("a3", ROOT / "scripts" / "make_audio_v3.py")
a3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a3)
SR, BELOW, PEAK_CAP = a3.SR, 21.0, 0.86     # 0.86 = -1.3 dBFS sample peak, leaves room for true-peak and AAC


def measure(p):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    sm = r.stderr[r.stderr.rindex("Summary:"):]
    return float(sm.split("I:")[1].split("LUFS")[0]), float(sm.split("Peak:")[1].split("dBFS")[0])


def main():
    voice_p, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    voice = a3.read_wav(voice_p)
    ev = json.loads(a3.SFX_JSON.read_text())["events"]
    gl = json.loads((ROOT / "output/ai-ad-portfolio/timing/timing-v2.json").read_text())["glide"]
    ref = float(np.percentile(np.abs(voice[np.abs(voice) > 0.02]), 99.5))
    sfx = np.zeros(len(voice)); table = []
    for e in ev:
        assert not (gl["start"] - 0.01 <= e["t"] <= gl["end"] + 0.01), e
        s = a3.sfx_sound(e["kind"], e["note"])
        vp, src = a3.voice_peak_around(voice, e["t"], ref)
        i = int(round(e["t"] * SR)); j = min(len(sfx), i + len(s))
        # every effect stays at the full 21 dB under the voice peak. Only where the voice itself is within a hair of full
        # scale, the EFFECT dips for a few ms so voice + effect never exceed PEAK_CAP. The voice is never touched.
        want = s[: j - i] * vp * 10 ** (-BELOW / 20)
        allowed = np.maximum(PEAK_CAP - np.abs(voice[i:j]) - np.abs(sfx[i:j]), 0.0)
        m = np.minimum(1.0, allowed / (np.abs(want) + 1e-12))
        dipped = int(np.sum(m < 1))
        if dipped:
            k = int(0.002 * SR)
            lo = np.minimum.reduce([np.roll(m, d) for d in range(-k, k + 1, 4)])      # widen each dip by +-2 ms
            m = np.minimum(m, np.convolve(lo, np.ones(2 * k + 1) / (2 * k + 1), mode="same"))
            m = np.minimum(m, lo)
        seg = want * m
        sfx[i:j] += seg
        pk = float(np.max(np.abs(seg)))
        table.append(dict(t=round(e["t"], 2), kind=e["kind"], label=e["label"], sfx_peak_dbfs=round(a3.db(pk), 1),
                          voice_peak_dbfs=round(a3.db(vp), 1), delta_db=round(a3.db(pk) - a3.db(vp), 1), dip_ms=round(dipped / SR * 1000, 2)))
    mix = voice + sfx
    assert np.max(np.abs(mix)) < 1.0
    a3.write_wav(out / "mix-final.wav", mix)
    back = a3.read_wav(out / "mix-final.wav")
    voice_err = float(np.max(np.abs(back - sfx - voice))) * 32768   # in 16-bit LSBs
    lufs, tp = measure(out / "mix-final.wav")
    X = np.abs(np.fft.rfft(sfx)) ** 2; f = np.fft.rfftfreq(len(sfx), 1 / SR)
    meta = dict(below_voice_db=BELOW, voice_gain_db=0.0, limiter="none", voice_vs_mix_max_error_lsb=round(voice_err, 2), lufs=lufs, true_peak_dbtp=tp,
                sfx_count=len(table), sfx_energy_share_1_4khz=round(float(X[(f >= 1000) & (f <= 4000)].sum() / X.sum()), 4),
                effects_lowered_below_16db=[t for t in table if t["dip_ms"] > 0], effects=table)
    (ROOT / "output/ai-ad-portfolio/timing/levels-v3-2.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(f"{'t(s)':>6} {'kind':<6} {'sfx pk':>8} {'voice pk':>9} {'delta':>7}  label")
    for r in table:
        print(f"{r['t']:6.2f} {r['kind']:<6} {r['sfx_peak_dbfs']:6.1f}dB {r['voice_peak_dbfs']:7.1f}dB {r['delta_db']:6.1f}  {r['label']}" + (f"  (effect dipped for {r['dip_ms']} ms where the voice is at full scale)" if r["dip_ms"] else ""))
    print(json.dumps({k: v for k, v in meta.items() if k not in ("effects", "effects_lowered_below_16db")}))
    print("lowered:", len(meta["effects_lowered_below_16db"]))


if __name__ == "__main__":
    main()
