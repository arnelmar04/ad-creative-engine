#!/usr/bin/env python3
"""US-2 emotion test: E1 = US-2 reference, exaggeration 0.8, cfg 0.35; E2 = new emotional US-2 reference (same description + seed 8, plus "speaking tenderly, deeply moved"), 0.7, cfg 0.4;
E3 = emotional reference, 0.8, cfg 0.35. Lines 14, 16, 18, 20 (OLD), each matched to -21 LUFS by volume gain only (true peak max -1.5 dBTP), joined with YOUNG-B lines 17 and 19 (approved takes, unchanged).
  ref    (Qwen venv)        design the emotional reference -> review/voices/us/US-2-emotional-ref.mp3
  lines  (Chatterbox venv)  usage: voice_emo2.py lines <lines.txt>"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import voice, voice_report
ROOT = voice.ROOT; OD = ROOT / "review/voices/us"; SC = Path("/tmp/claude-0/s/787991654503/scratchpad/voice/emo2"); SC.mkdir(parents=True, exist_ok=True)
BASE = json.loads((ROOT / "voices/us/us-2.json").read_text()); DESC = BASE["description"] + ", speaking tenderly, deeply moved"
TEXT = "When your mother was born, I held her in one hand. I remember thinking, this is the most precious thing I will ever be given."
VERS = {"E1": ("neutral", 0.8, 0.35), "E2": ("emotional", 0.7, 0.4), "E3": ("emotional", 0.8, 0.35)}

def ref():
    m = voice.load_model(voice.MODEL); w = SC / "US-2-emotional-ref.wav"; voice.speak(m, DESC, BASE["seed"], TEXT, w)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(w), "-ac", "1", "-c:a", "libmp3lame", "-b:a", "96k", str(OD / "US-2-emotional-ref.mp3")], check=True)
    (ROOT / "voices/us/us-2-emotional.json").write_text(json.dumps(dict(model=voice.MODEL, description=DESC, seed=BASE["seed"], ref_audio="review/voices/us/US-2-emotional-ref.mp3", ref_text=TEXT), indent=1) + "\n")

def lines(lines_file):
    import numpy as np, soundfile as sf, torch
    from chatterbox.tts import ChatterboxTTS
    rows = voice.parse_dialogue(lines_file); texts = {n: t for n, (w, t) in enumerate(rows, 1)}; m = ChatterboxTTS.from_pretrained(device="cpu")
    refs = {}
    for k, f in (("neutral", OD / "US-2-ref.mp3"), ("emotional", OD / "US-2-emotional-ref.mp3")):
        refs[k] = SC / f"{k}-ref.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-ac", "1", "-ar", "24000", str(refs[k])], check=True)
    rp = {k: voice_report.f0(*sf.read(str(v), dtype="float32"))[0] for k, v in refs.items()}
    def ltas(x, sr):
        n = 2048; fr = [x[i:i + n] * np.hanning(n) for i in range(0, len(x) - n, 512) if np.sqrt((x[i:i + n] ** 2).mean()) > 0.02]; S = np.mean([np.abs(np.fft.rfft(f)) ** 2 for f in fr], 0); fq = np.fft.rfftfreq(n, 1 / sr); return np.log10(S[(fq > 80) & (fq < 5000)] + 1e-9)
    def sim(a, b): a = a - a.mean(); b = b - b.mean(); return float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))
    ref0 = sf.read(str(refs["neutral"]), dtype="float32"); L0 = ltas(*ref0)
    print(f"US-2 neutral reference {rp['neutral']:.0f} Hz | emotional reference {rp['emotional']:.0f} Hz, spectrum similarity to neutral {sim(ltas(*sf.read(str(refs['emotional']), dtype='float32')), L0):.3f}")
    TI = -21.0; young = {n: SC.parent / "cb" / f"line-{n:02d}-young-higher.wav" for n in (17, 19)}
    for name, (rk, ex, cfg) in VERS.items():
        gained = []; lines_info = []
        for n in (14, 16, 18, 20):
            who, text = rows[n - 1]; o = SC / f"{name}-line-{n:02d}.wav"
            def gen(t, out):
                torch.manual_seed(7); w = m.generate(t, audio_prompt_path=str(refs[rk]), exaggeration=ex, cfg_weight=cfg, temperature=0.8); sf.write(str(out), w.squeeze().numpy(), m.sr)
            if n == 14:
                a, b = text.split(" Then to"); b = "Then to" + b; oa, ob = SC / f"{name}-l14a.wav", SC / f"{name}-l14b.wav"; gen(a, oa); gen(b, ob)
                xa, sr = sf.read(str(oa), dtype="float32"); xb, _ = sf.read(str(ob), dtype="float32"); sf.write(str(o), np.concatenate([xa, np.zeros(int(0.45 * sr), np.float32), xb]), sr)
            else: gen(text, o)
            I0, tp0 = voice_report.lufs(o); g = round(TI - I0, 2)
            if tp0 + g > -1.5: g = round(-1.5 - tp0, 2); print(f"  {name} line {n}: gain limited to {g} dB by the -1.5 dBTP rule")
            gf = SC / f"{name}-line-{n:02d}-gain.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(o), "-af", f"volume={g}dB", "-c:a", "pcm_f32le", str(gf)], check=True)
            gained.append((n, gf, who, text)); lines_info.append((n, gf, g, I0))
        for n in (17, 19): gained.append((n, young[n], "young", rows[n - 1][1]))
        gained.sort(key=lambda r: r[0])
        voice.join(gained, {14: 1.0, 18: 2.0}, 0.3, OD / f"US-2-{name}-lines.mp3", SC / f"{name}-timings.json")
        print(f"{name}: reference {rk}, exaggeration {ex}, cfg_weight {cfg}")
        for n, gf, g, I0 in lines_info:
            r = voice_report.analyse([gf], texts)[0]; x, sr = sf.read(str(gf), dtype="float32"); s = sim(ltas(x, sr), L0)
            print(f"  line {n}: pitch {r['pitch_hz']} Hz ({r['pitch_hz'] / rp['neutral'] * 100 - 100:+.0f}% vs US-2 reference), spectrum similarity to US-2 {s:.3f}, {r['wps']} w/s, {r['lufs']} LUFS, TP {r['tp']} dBFS, gain {g:+.2f} dB")

if __name__ == "__main__": ref() if sys.argv[1] == "ref" else lines(sys.argv[2])
