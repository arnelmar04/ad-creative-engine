#!/usr/bin/env python3
"""Chatterbox (MIT code and weights, ResembleAI/chatterbox) test: clone the neutral OLD-C and YOUNG-B reference clips with 3 exaggeration settings, lines 14 to 19.
Chatterbox copies the voice of the reference and has an `exaggeration` control for emotion. Same seed for every take, cfg_weight 0.5, temperature 0.8.
Silence is the only thing added (a pause inside line 14 = two clips). No filter, pitch shift or stretch. Needs a venv with chatterbox-tts (outside the repo).
usage: voice_chatterbox.py <lines.txt>"""
import json, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import voice, voice_report
import numpy as np, soundfile as sf, torch, torchaudio as ta
from chatterbox.tts import ChatterboxTTS
ROOT = voice.ROOT; OD = ROOT / "review/voices/chatterbox"; SC = Path("/tmp/claude-0/s/787991654503/scratchpad/voice/cb"); SC.mkdir(parents=True, exist_ok=True)
REF = {"old": "review/voices/options/OLD-C-ref.mp3", "young": "review/voices/options/YOUNG-B-ref.mp3"}
SET = {"low": 0.35, "medium": 0.5, "higher": 0.7}; SEED = 7
rows = voice.parse_dialogue(sys.argv[1]); texts = {n: t for n, (w, t) in enumerate(rows, 1)}
refw = {}
for k, f in REF.items():
    refw[k] = SC / f"{k}-ref.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ROOT / f), "-ac", "1", "-ar", "24000", str(refw[k])], check=True)
t0 = time.time(); m = ChatterboxTTS.from_pretrained(device="cpu"); print(f"model loaded in {time.time() - t0:.1f} s", flush=True)
def gen(text, who, ex, out):
    torch.manual_seed(SEED); t = time.time()
    w = m.generate(text, audio_prompt_path=str(refw[who]), exaggeration=ex, cfg_weight=0.5, temperature=0.8); took = time.time() - t
    x = w.squeeze().numpy(); sf.write(str(out), x, m.sr); return len(x) / m.sr, took
res = []
for name, ex in SET.items():
    files = []
    for n in range(14, 20):
        who, text = rows[n - 1]; o = SC / f"line-{n:02d}-{who}-{name}.wav"
        if n == 14:
            a, b = text.split(" Then to"); b = "Then to" + b; oa, ob = SC / f"l14a-{name}.wav", SC / f"l14b-{name}.wav"; gen(a, who, ex, oa); gen(b, who, ex, ob)
            xa, sr = sf.read(str(oa), dtype="float32"); xb, _ = sf.read(str(ob), dtype="float32"); sf.write(str(o), np.concatenate([xa, np.zeros(int(0.45 * sr), np.float32), xb]), sr)
        else: gen(text, who, ex, o)
        files.append((n, o, who, text)); print(f"{name} line {n} done", flush=True)
    voice.join(files, {14: 1.0, 15: 1.0, 18: 2.0}, 0.3, OD / f"lines-14-19-{name}.mp3", SC / f"timings-{name}.json")
    for n, o, who, _ in files:
        r = voice_report.analyse([o], texts)[0]; r.update(who=who, setting=name, exaggeration=ex); res.append(r)
json.dump(res, open(SC / "report.json", "w"))
for who in ("old", "young"):
    ref, sr = sf.read(str(refw[who]), dtype="float32"); rp = voice_report.f0(ref, sr)[0]; print(f"{who.upper()} reference pitch {rp:.0f} Hz")
    for name in SET:
        sel = [r for r in res if r["who"] == who and r["setting"] == name]
        print(f"  {name} (exaggeration {SET[name]}): " + ", ".join(f"line {r['line']}: {r['pitch_hz']} Hz ({r['pitch_hz'] / rp * 100 - 100:+.0f}%), {r['wps']} w/s, {r['lufs']} LUFS" for r in sel))
