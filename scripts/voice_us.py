#!/usr/bin/env python3
"""US-1..3: US-1 re-designed with a clear General American accent (VoiceDesign, seeds 7, 8, 9), cloned with Chatterbox at exaggeration 0.7 for lines 14, 16, 18, each line matched to -21 LUFS by volume gain only, joined with YOUNG-B line 17.
  refs   (Qwen venv):        design 3 reference clips -> review/voices/us/US-N-ref.mp3, voices/us/us-N.json
  lines  (Chatterbox venv):  lines 14, 16, 18 per option, then a plain volume gain so OLD matches the YOUNG take loudness (true peak max -1.5 dBTP; no filter, compressor, stretch or pitch shift)
usage: voice_us.py refs | lines <lines.txt>"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import voice, voice_report
ROOT = voice.ROOT; OD = ROOT / "review/voices/us"; VD = ROOT / "voices/us"; SC = Path("/tmp/claude-0/s/787991654503/scratchpad/voice/us"); SC.mkdir(parents=True, exist_ok=True)
DESC = "American man in his late 70s, born and raised in the American Midwest, General American accent, not British, aged, slightly husky and soft, warm, wise, full of feeling, clear, natural pace"
REF_TEXT = "I have lived long enough to know that the simple answers are usually the ones worth keeping. Let me tell you why."
SEEDS = {1: 7, 2: 8, 3: 9}; EX = 0.7; GAIN_TP = -1.5

def mp3(w, o, k=96): o.parent.mkdir(parents=True, exist_ok=True); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(w), "-ac", "1", "-c:a", "libmp3lame", "-b:a", f"{k}k", str(o)], check=True)

def refs():
    VD.mkdir(parents=True, exist_ok=True); m = voice.load_model(voice.MODEL)
    for i, seed in SEEDS.items():
        w = SC / f"US-{i}-ref.wav"; print(f"design US-{i} (seed {seed})"); voice.speak(m, DESC, seed, REF_TEXT, w); mp3(w, OD / f"US-{i}-ref.mp3")
        (VD / f"us-{i}.json").write_text(json.dumps(dict(model=voice.MODEL, description=DESC, seed=seed, ref_audio=f"review/voices/us/US-{i}-ref.mp3", ref_text=REF_TEXT, chatterbox_exaggeration=EX), indent=1) + "\n")

def lines(lines_file):
    import numpy as np, soundfile as sf, torch
    from chatterbox.tts import ChatterboxTTS
    rows = voice.parse_dialogue(lines_file); texts = {n: t for n, (w, t) in enumerate(rows, 1)}; m = ChatterboxTTS.from_pretrained(device="cpu")
    def gen(text, ref, out):
        torch.manual_seed(7); w = m.generate(text, audio_prompt_path=str(ref), exaggeration=EX, cfg_weight=0.5, temperature=0.8); sf.write(str(out), w.squeeze().numpy(), m.sr)
    # target loudness: the approved YOUNG takes (higher = 0.7): integrated loudness of lines 15, 17, 19 joined as they are
    ys = [SC.parent / "cb" / f"line-{n:02d}-young-higher.wav" for n in (15, 17, 19)]; yx = np.concatenate([sf.read(str(f), dtype="float32")[0] for f in ys]); sf.write(str(SC / "young-concat.wav"), yx, 24000); TI, TP_Y = voice_report.lufs(SC / "young-concat.wav")
    print(f"YOUNG (unchanged) loudness {TI} LUFS, true peak {TP_Y} dBFS"); out = []
    for i in SEEDS:
        ref = SC / f"US-{i}-ref-in.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(OD / f"US-{i}-ref.mp3"), "-ac", "1", "-ar", "24000", str(ref)], check=True)
        rx, rsr = sf.read(str(ref), dtype="float32"); rp = voice_report.f0(rx, rsr)[0]; files = []; gains = {}
        for n in (14, 16, 18):
            who, text = rows[n - 1]; o = SC / f"line-{n:02d}-us{i}.wav"
            if n == 14:
                a, b = text.split(" Then to"); b = "Then to" + b; oa, ob = SC / f"l14a-{i}.wav", SC / f"l14b-{i}.wav"; gen(a, ref, oa); gen(b, ref, ob)
                xa, sr = sf.read(str(oa), dtype="float32"); xb, _ = sf.read(str(ob), dtype="float32"); sf.write(str(o), np.concatenate([xa, np.zeros(int(0.45 * sr), np.float32), xb]), sr)
            else: gen(text, ref, o)
            files.append((n, o, who, text)); print(f"US-{i} line {n} done", flush=True)
        gained = []
        for n, f, who, text in files:
            I0, tp0 = voice_report.lufs(f); g = round(TI - I0, 2)
            if tp0 + g > GAIN_TP: g = round(GAIN_TP - tp0, 2); print(f"  line {n}: gain limited to {g} dB by the -1.5 dBTP rule")
            gf = SC / f"line-{n:02d}-us{i}-gain.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-af", f"volume={g}dB", "-c:a", "pcm_f32le", str(gf)], check=True); gained.append((n, gf, who, text)); gains[n] = (I0, g)
        gained.insert(2, (17, SC.parent / "cb" / "line-17-young-higher.wav", "young", rows[16][1]))   # approved YOUNG-B take, unchanged
        voice.join(gained, {14: 1.0}, 0.3, OD / f"US-{i}-lines.mp3", SC / f"us{i}-timings.json")
        print(f"US-{i}: reference pitch {rp:.0f} Hz")
        for n, gf, who, text in gained:
            r = voice_report.analyse([gf], texts)[0]; print(f"  line {n} {who.upper()}: pitch {r['pitch_hz']} Hz ({r['pitch_hz'] / rp * 100 - 100:+.0f}% vs OLD reference), {r['wps']} w/s, {r['lufs']} LUFS, TP {r['tp']} dBFS" + (f", gain {gains[n][1]:+.2f} dB (was {gains[n][0]} LUFS)" if n in gains else ", unchanged"))
        out.append(dict(option=i, ref_pitch=round(rp), gain_db=g))
    json.dump(out, open(SC / "report.json", "w"))

if __name__ == "__main__": refs() if sys.argv[1] == "refs" else lines(sys.argv[2])
