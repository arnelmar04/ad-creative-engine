#!/usr/bin/env python3
"""Synthesize music + UI sound effects for portfolio v2 and mix them under the voice.

No downloads, no generated media: everything is computed here with numpy.
Re-run:  python3 -I scripts/make_audio_v2.py <voice.wav> <out_dir>
Outputs in <out_dir>: music.wav, sfx.wav, mix.wav (pre-loudnorm), mix-norm.wav, levels.json
Reads event times from output/ai-ad-portfolio/timing/sfx-v2.json.
"""
import json, subprocess, sys, wave
from pathlib import Path
import numpy as np

SR = 48000
ROOT = Path(__file__).resolve().parent.parent
SFX_JSON = ROOT / "output/ai-ad-portfolio/timing/sfx-v2.json"
BPM = 96
BEAT = 60 / BPM          # 0.625 s
EIGHTH = BEAT / 2
CHORD_LEN = BEAT * 8     # two 4/4 bars = 5 s
FULL_FROM = 7.0          # full arrangement starts here
END_CARD = 46.13         # final A(add9) starts here
MUSIC_UNDER_VOICE_DB = 23.0   # music RMS vs speech RMS
DUCK_DB = 6.0
SFX_UNDER_VOICE_DB = 24.0     # sfx peak vs voice RMS-based reference (see peak ref below)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)

# A major only. MIDI numbers.
A, B, Cs, D, E, Fs, Gs = 57, 59, 61, 62, 64, 66, 68
CHORDS = {
    "A": [57, 61, 64],           # A C# E
    "D": [62, 66, 69],           # D F# A
    "E": [64, 68, 71],           # E G# B
    "Aadd9": [57, 61, 64, 71],   # A C# E B
}
ROOTS = {"A": 45, "D": 38, "E": 40, "Aadd9": 45}
PROG = ["A", "D", "E", "D"]


def read_wav(p):
    with wave.open(str(p)) as w:
        n, ch, sr = w.getnframes(), w.getnchannels(), w.getframerate()
        d = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float64) / 32768
    d = d.reshape(-1, ch).mean(axis=1)
    assert sr == SR, sr
    return d


def write_wav(p, x):
    x = np.clip(x, -1, 1)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def add(buf, t, sig):
    i = int(round(t * SR))
    j = min(len(buf), i + len(sig))
    if i < len(buf) and j > i:
        buf[i:j] += sig[: j - i]


def chord_at(t):
    if t >= END_CARD:
        return "Aadd9", END_CARD, None
    k = int(t // CHORD_LEN)
    return PROG[k % 4], k * CHORD_LEN, min((k + 1) * CHORD_LEN, END_CARD)


def chord_segments(total):
    segs, t = [], 0.0
    while t < END_CARD - 1e-6:
        name = PROG[int(round(t / CHORD_LEN)) % 4]
        end = min(t + CHORD_LEN, END_CARD)
        segs.append((name, t, end)); t = end
    segs.append(("Aadd9", END_CARD, total))
    return segs


def pad_voice(freq, dur):
    """Soft saw (6 partials, 1/n) + sine, gently detuned pair -> naturally low-passed."""
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros_like(t)
    for det in (-0.004, 0.004):
        f = freq * (1 + det)
        for h in range(1, 7):
            out += np.sin(2 * np.pi * f * h * t) / h * (0.5 if h > 1 else 1)
    out += 0.8 * np.sin(2 * np.pi * freq * t)
    return out / 4


def pluck(freq, dur=0.55):
    t = np.arange(int(dur * SR)) / SR
    s = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 14) \
        + 0.12 * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t * 20)
    env = np.exp(-t * 7.5) * np.minimum(1, t / 0.004)
    return s * env


def bass(freq, dur=1.1):
    t = np.arange(int(dur * SR)) / SR
    s = np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * 2 * freq * t)
    env = np.minimum(1, t / 0.03) * np.exp(-t * 2.2)   # soft attack: no thump
    return s * env


def shaker(dur=0.07, seed=[0]):
    rng = np.random.default_rng(seed[0]); seed[0] += 1
    n = rng.standard_normal(int(dur * SR))
    n = np.diff(n, prepend=0)  # tilt to highs
    t = np.arange(len(n)) / SR
    return n * np.exp(-t * 55) * np.minimum(1, t / 0.006)


def build_music(total):
    n = int(total * SR)
    pad = np.zeros(n); plk = np.zeros(n); bas = np.zeros(n); shk = np.zeros(n)
    for name, t0, t1 in chord_segments(total):
        notes = CHORDS[name]
        dur = (t1 - t0) + 0.6
        env_t = np.arange(int(dur * SR)) / SR
        env = np.minimum(1, env_t / 0.5) * np.clip((t1 - t0 + 0.5 - env_t) / 0.5, 0, 1)
        if name == "Aadd9":
            env = np.minimum(1, env_t / 0.6)
        for m in notes:
            add(pad, t0, pad_voice(midi(m - 12 if m > 66 else m), dur) * env)
        if name == "Aadd9":   # slight lift: octave-up add9 shimmer joins after 0.8 s
            lift = pad_voice(midi(83), dur) * np.minimum(1, np.clip(env_t - 0.8, 0, None) / 1.0) * 0.5
            add(pad, t0, lift)
        # arpeggio (eighths) over chord tones, two octaves
        arp = [notes[0] + 12, notes[1] + 12, notes[2] + 12, notes[1] + 24] if name != "Aadd9" \
            else [57 + 12, 61 + 12, 64 + 12, 71 + 12, 64 + 12, 61 + 12]
        k = 0; t = t0
        while t < t1 - 1e-6:
            full = t >= FULL_FROM
            sparse_ok = (k % 4 == 0)
            if full or sparse_ok:
                a = 1.0 if full else 0.8
                add(plk, t, pluck(midi(arp[k % len(arp)])) * a)
            if full and name != "Aadd9" and (k % 4 == 0):
                add(bas, t, bass(midi(ROOTS[name])))
            if full and name != "Aadd9" and (k % 2 == 1):
                add(shk, t, shaker())
            k += 1; t += EIGHTH
        if name == "Aadd9":
            add(bas, t0, bass(midi(45), 3.0))
    # stage 1: 0-7 s pad + sparse plucks only (no bass/shaker: they begin at FULL_FROM)
    mus = pad * 0.55 + plk * 0.5 + bas * 0.55 + shk * 0.05
    # fade in 1.5 s, fade out over the last 2 s
    t = np.arange(n) / SR
    mus *= np.clip(t / 1.5, 0, 1) ** 1.5
    mus *= np.clip((total - t) / 2.0, 0, 1)
    # light 1-4 kHz: gentle one-pole low-pass at ~3.5 kHz on the whole bus
    a = np.exp(-2 * np.pi * 3500 / SR)
    y = onepole_lp(mus, a)
    return y


def onepole_lp(x, a):
    # vectorised via ffmpeg-free scan in chunks (fast enough for ~2.5M samples)
    y = np.empty_like(x); s = 0.0; b = 1 - a
    for i in range(len(x)):
        s = b * x[i] + a * s
        y[i] = s
    return y


def sfx_sound(kind, f):
    if kind == "pop":
        t = np.arange(int(0.22 * SR)) / SR
        fr = f * (0.7 + 0.3 * (1 - np.exp(-t * 60)))
        ph = 2 * np.pi * np.cumsum(fr) / SR
        return np.sin(ph) * np.exp(-t * 22) * np.minimum(1, t / 0.003)
    if kind == "tick":
        t = np.arange(int(0.08 * SR)) / SR
        return (np.sin(2 * np.pi * f * t) * np.exp(-t * 70)) * np.minimum(1, t / 0.001)
    if kind == "ding":
        t = np.arange(int(0.9 * SR)) / SR
        s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 5)
        return s * np.exp(-t * 5.5) * np.minimum(1, t / 0.002)
    if kind == "click":
        rng = np.random.default_rng(7)
        t = np.arange(int(0.05 * SR)) / SR
        nz = np.diff(rng.standard_normal(len(t)), prepend=0) * 0.35
        return (np.sin(2 * np.pi * f * t) * 0.8 + nz) * np.exp(-t * 110) * np.minimum(1, t / 0.0008)
    if kind == "chime":
        t = np.arange(int(1.6 * SR)) / SR
        s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.5 * t) * np.exp(-t * 1.5) \
            + 0.25 * np.sin(2 * np.pi * f * 2 * t)
        return s * np.exp(-t * 2.6) * np.minimum(1, t / 0.004)
    raise ValueError(kind)


NOTE = {"A5": 81, "B5": 83, "C#6": 85, "E6": 88, "F#6": 90}


def build_sfx(total):
    ev = json.loads(SFX_JSON.read_text())["events"]
    buf = np.zeros(int(total * SR))
    for e in ev:
        add(buf, e["t"], sfx_sound(e["kind"], midi(NOTE[e["note"]])))
    return buf, len(ev)


def smooth_env(x, win_s=0.05):
    w = int(win_s * SR)
    p = np.convolve(x * x, np.ones(w) / w, mode="same")
    return np.sqrt(p)


def duck_gain(voice, down_db):
    env = smooth_env(voice, 0.05)
    speaking = (env > 10 ** (-48 / 20)).astype(float)
    # attack 30 ms, release 250 ms on gain
    g = np.empty_like(speaking); cur = 0.0
    ak, rl = np.exp(-1 / (0.03 * SR)), np.exp(-1 / (0.25 * SR))
    for i, s in enumerate(speaking):
        c = ak if s > cur else rl
        cur = c * cur + (1 - c) * s
        g[i] = cur
    return 10 ** (-down_db * g / 20)


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)


def main():
    voice_p, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    voice = read_wav(voice_p); total = len(voice) / SR
    music = build_music(total)
    sfx, n_sfx = build_sfx(total)
    write_wav(out / "music-raw.wav", music / (np.max(np.abs(music)) + 1e-9) * 0.5)

    speaking = smooth_env(voice, 0.05) > 10 ** (-48 / 20)
    v_rms = rms_db(voice[speaking])
    # music: RMS (unducked, over speech region) = voice RMS - 23 dB, then ducking -6 dB more while speaking
    music *= 10 ** ((v_rms - MUSIC_UNDER_VOICE_DB - rms_db(music[speaking])) / 20)
    music_d = music * duck_gain(voice, DUCK_DB)
    # sfx: peak = voice speech RMS - (24 - 12) dB, i.e. ~24 dB under voice peaks (speech crest ~12 dB)
    sfx *= 10 ** ((v_rms + 12 - SFX_UNDER_VOICE_DB - 20 * np.log10(np.max(np.abs(sfx)))) / 20)
    write_wav(out / "sfx-raw.wav", sfx)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out / "sfx-raw.wav"), "-af", "highpass=f=200",
                    str(out / "sfx.wav")], check=True)
    sfx = read_wav(out / "sfx.wav")[: len(voice)]
    mix = voice + music_d[: len(voice)] + np.pad(sfx, (0, len(voice) - len(sfx)))
    write_wav(out / "music.wav", music_d)
    write_wav(out / "mix.wav", mix * 0.5)

    # loudness: measure, apply gain to -14 LUFS, then a look-ahead limiter at -2 dBFS (keeps true peak < -1)
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(out / "mix.wav"), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    summ = r.stderr[r.stderr.rindex("Summary:"):]
    meas = float(summ.split("I:")[1].split("LUFS")[0])
    gain = -14.0 - meas
    def measure(path):
        r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                           capture_output=True, text=True)
        return float(r.stderr[r.stderr.rindex("Summary:"):].split("I:")[1].split("LUFS")[0])
    for _ in range(8):   # the limiter eats some loudness, so nudge the gain until we land on -14 LUFS
        lim = f"volume={gain:.2f}dB,alimiter=limit=0.794:attack=5:release=60:level=disabled"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out / "mix.wav"), "-af", lim,
                        "-ar", "48000", "-c:a", "pcm_s16le", str(out / "mix-norm.wav")], check=True)
        got = measure(out / "mix-norm.wav")
        if abs(got + 14) < 0.15:
            break
        gain += -14 - got
    levels = {"voice_speech_rms_db": round(v_rms, 2),
              "music_rms_vs_voice_db": round(-MUSIC_UNDER_VOICE_DB, 1), "duck_db": DUCK_DB,
              "sfx_count": n_sfx, "sfx_peak_vs_voice_peak_db": -SFX_UNDER_VOICE_DB, "sfx_highpass_hz": 200}
    (out / "levels.json").write_text(json.dumps(levels, indent=1))
    print(json.dumps(levels))


if __name__ == "__main__":
    main()
