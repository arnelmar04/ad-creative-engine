#!/usr/bin/env python3
"""OLD voice from Kokoro American male voices (Apache-2.0 code, model card apache-2.0): a short reference clip per voice (am_michael, am_onyx, am_fenrir, am_santa), cloned with Chatterbox
at exaggeration 0.45, cfg_weight 0.5. Question and answer pairs YOUNG then OLD: lines 1-2, 9-10, 17-18, gap 0.3 s. OLD lines are matched to -21 LUFS by volume gain only
(true peak max -1.5 dBTP). YOUNG-B (Chatterbox 0.7, seed 7): the approved line 17 is used as it is; lines 1 and 9 are new takes made with the same locked recipe.
  refs   (Kokoro venv)       -> review/voices/kokoro/<voice>-ref.mp3
  lines  (Chatterbox venv)   usage: voice_kokoro.py lines <lines.txt>"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import voice, voice_report
ROOT = voice.ROOT; OD = ROOT / "review/voices/kokoro"; SC = Path("/tmp/claude-0/s/787991654503/scratchpad/voice/kk"); SC.mkdir(parents=True, exist_ok=True)
VOICES = ["am_michael", "am_onyx", "am_fenrir", "am_santa"]
REF_TEXT = "Let me explain it simply. Most good ideas are easy to follow, if you take them one step at a time and listen carefully."
OLD_TEXT = {2: "Good question. Where would you expect a king to be born?", 10: "Think about it. If someone falls into a deep pit, can you help by shouting from the top?", 18: "Let me ask you. Why do you think he chose the lowest place?"}
EX, CFG, SEED = 0.45, 0.5, 7

def refs():
    import numpy as np, soundfile as sf
    from kokoro import KPipeline
    p = KPipeline(lang_code="a")
    for v in VOICES:
        x = np.concatenate([np.asarray(a) for _, _, a in p(REF_TEXT, voice=v, speed=1.0)]); w = SC / f"{v}-ref.wav"; sf.write(str(w), x, 24000)
        OD.mkdir(parents=True, exist_ok=True); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(w), "-ac", "1", "-c:a", "libmp3lame", "-b:a", "96k", str(OD / f"{v}-ref.mp3")], check=True)
        print(f"{v}: {len(x) / 24000:.2f} s, pitch {voice_report.f0(x, 24000)[0]:.0f} Hz")

def lines(lines_file):
    import numpy as np, soundfile as sf, torch
    from chatterbox.tts import ChatterboxTTS
    rows = voice.parse_dialogue(lines_file); texts = {n: t for n, (w, t) in enumerate(rows, 1)}; texts.update(OLD_TEXT); m = ChatterboxTTS.from_pretrained(device="cpu"); TI = -21.0
    def gen(text, ref, ex, cfg, out):
        torch.manual_seed(SEED); w = m.generate(text, audio_prompt_path=str(ref), exaggeration=ex, cfg_weight=cfg, temperature=0.8); sf.write(str(out), w.squeeze().numpy(), m.sr)
    def gain(f, name):
        I0, tp0 = voice_report.lufs(f); g = round(TI - I0, 2)
        if tp0 + g > -1.5: g = round(-1.5 - tp0, 2); print(f"  {name}: gain limited to {g} dB by the -1.5 dBTP rule")
        o = f.with_name(f.stem + "-gain.wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-af", f"volume={g}dB", "-c:a", "pcm_f32le", str(o)], check=True); return o, g
    yref = SC / "young-ref.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ROOT / "review/voices/options/YOUNG-B-ref.mp3"), "-ac", "1", "-ar", "24000", str(yref)], check=True)
    young = {17: SC.parent / "cb" / "line-17-young-higher.wav"}
    for n in (1, 9):   # new takes, YOUNG-B locked recipe (exaggeration 0.7, cfg 0.5, seed 7)
        o = SC / f"young-line-{n:02d}.wav"; gen(rows[n - 1][1], yref, 0.7, 0.5, o); young[n], g = gain(o, f"YOUNG line {n}"); print(f"YOUNG line {n} gain {g:+.2f} dB")
    for v in VOICES:
        ref = SC / f"{v}-in.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(OD / f"{v}-ref.mp3"), "-ac", "1", "-ar", "24000", str(ref)], check=True)
        rp = voice_report.f0(*sf.read(str(ref), dtype="float32"))[0]; files = []; info = {}
        for q, a in ((1, 2), (9, 10), (17, 18)):
            files.append((q, young[q], "young", rows[q - 1][1]))
            o = SC / f"{v}-line-{a:02d}.wav"; gen(OLD_TEXT[a], ref, EX, CFG, o); go, g = gain(o, f"{v} line {a}"); files.append((a, go, "old", OLD_TEXT[a])); info[a] = g
        voice.join(files, {}, 0.3, OD / f"{v}-qa.mp3", SC / f"{v}-timings.json")
        print(f"{v}: reference pitch {rp:.0f} Hz")
        for n, f, who, t in files:
            r = voice_report.analyse([f], texts)[0]
            print(f"  line {n} {who.upper()}: pitch {r['pitch_hz']} Hz" + (f" ({r['pitch_hz'] / rp * 100 - 100:+.0f}% vs reference)" if who == "old" else "") + f", {r['wps']} w/s, {r['lufs']} LUFS, TP {r['tp']} dBFS" + (f", gain {info[n]:+.2f} dB" if n in info else ""))

if __name__ == "__main__": refs() if sys.argv[1] == "refs" else lines(sys.argv[2])
