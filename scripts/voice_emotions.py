#!/usr/bin/env python3
"""Emotional reference clips + takes. The Base (clone) model has no emotion setting: it copies the delivery of the reference clip. So each emotion is its own
short synthetic reference of the SAME character (same description, same seed, plus the emotion words), designed with the VoiceDesign model, and a line is cloned from the
reference that has the delivery it needs. usage: voice_emotions.py refs | takes <lines.txt> | analyse
Silence is the only thing added (a pause inside line 14 is two clips with silence between). No filter, pitch shift or stretch."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import voice, voice_report
import numpy as np, soundfile as sf
ROOT = voice.ROOT; ED = ROOT / "review/voices/emotions"; VD = ROOT / "voices/emotions"; SC = Path("/tmp/claude-0/s/787991654503/scratchpad/voice/emo")
OPT = {"OLD": json.loads((ROOT / "voices/options/old-c.json").read_text()), "YOUNG": json.loads((ROOT / "voices/options/young-b.json").read_text())}
# (character, emotion): (words to add to the locked description, reference text spoken in that emotion)
EMO = {
 ("OLD", "tender"): ("tender and serious, speaking softly and slowly with deep feeling", "When he was small, I held him just like that. Some moments you keep in your heart for the rest of your life."),
 ("OLD", "sure"): ("gentle and sure, quietly hopeful, the voice lifting warmly at the end of a sentence", "I am certain of this. It is the truest thing I know, and it has carried me through every hard year."),
 ("OLD", "soft"): ("soft, warm and kind, asking a real question slowly, with patience", "Tell me, what do you think it means? Take your time. I truly want to hear what you think."),
 ("YOUNG", "stunned"): ("stunned and quiet, slower, taking it in", "Wait. That cannot be right. You mean he knew, the whole time? I did not expect that at all."),
 ("YOUNG", "ashamed"): ("vulnerable, a little ashamed, quiet and hesitant", "I have done things I am not proud of. I do not know if someone like me even gets to ask."),
 ("YOUNG", "moved"): ("moved and hopeful, realizing it, a little breathless and warm", "Oh. I think I finally get it. It was never about being good enough. It was for me."),
}
LINE = {14: ("OLD", "tender"), 15: ("YOUNG", "stunned"), 16: ("OLD", "sure"), 17: ("YOUNG", "ashamed"), 18: ("OLD", "soft"), 19: ("YOUNG", "moved")}
SEEDS = [7, 8, 9]
def mp3(w, o): o.parent.mkdir(parents=True, exist_ok=True); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(w), "-ac", "1", "-c:a", "libmp3lame", "-b:a", "96k", str(o)], check=True)

def refs():
    SC.mkdir(parents=True, exist_ok=True); VD.mkdir(parents=True, exist_ok=True); m = voice.load_model(voice.MODEL)
    for (ch, emo), (add, text) in EMO.items():
        o = OPT[ch]; desc = o["description"].replace(", American English", f", {add}, American English"); w = SC / f"{ch}-{emo}-ref.wav"
        print(f"design {ch}-{emo} (seed {o['seed']})"); voice.speak(m, desc, o["seed"], text, w); mp3(w, ED / f"{ch}-{emo}-ref.mp3")
        (VD / f"{ch.lower()}-{emo}.json").write_text(json.dumps(dict(model=voice.MODEL, clone_model=voice.CLONE, description=desc, seed=o["seed"], ref_audio=f"review/voices/emotions/{ch}-{emo}-ref.mp3", ref_text=text), indent=1) + "\n")
        x, sr = sf.read(str(w), dtype="float32"); print(f"  reference pitch {voice_report.f0(x, sr)[0]:.0f} Hz")

def takes(lines_file):
    rows = voice.parse_dialogue(lines_file); base = voice.load_model(voice.CLONE); P = {}
    for (ch, emo) in EMO: P[(ch, emo)] = voice.ref_prompt(base, json.loads((VD / f"{ch.lower()}-{emo}.json").read_text()))
    for seed in SEEDS:
        files = []
        for n in range(14, 20):
            ch, emo = LINE[n]; text = rows[n - 1][1]; o = SC / f"line-{n:02d}-{ch.lower()}-take{seed}.wav"
            if n == 14:    # small pause before "Then to a cross." : two clips, silence between
                a, b = text.split(" Then to"); b = "Then to" + b; oa, ob = SC / f"l14a-{seed}.wav", SC / f"l14b-{seed}.wav"
                voice.speak(base, None, seed, a, oa, P[(ch, emo)]); voice.speak(base, None, seed, b, ob, P[(ch, emo)])
                xa, sr = sf.read(str(oa), dtype="float32"); xb, _ = sf.read(str(ob), dtype="float32"); sf.write(str(o), np.concatenate([xa, np.zeros(int(0.45 * sr), np.float32), xb]), sr)
            else: voice.speak(base, None, seed, text, o, P[(ch, emo)])
            files.append((n, o, ch.lower(), text))
        voice.join(files, {14: 1.0, 15: 1.0, 18: 2.0}, 0.3, ED / f"lines-14-19-take{seed}.mp3", SC / f"timings-{seed}.json")

def analyse(lines_file):
    texts = {n: t for n, (w, t) in enumerate(voice.parse_dialogue(lines_file), 1)}; rs = []
    for seed in SEEDS:
        for n in range(14, 20): r = voice_report.analyse([SC / f"line-{n:02d}-{LINE[n][0].lower()}-take{seed}.wav"], texts)[0]; r["who"] = LINE[n][0].lower(); r["take"] = seed; r["emo"] = LINE[n][1]; rs.append(r)
    for ch in ("old", "young"):
        sel = [r for r in rs if r["who"] == ch]; print(ch.upper(), "line emotion take pitch(Hz) w/s LUFS")
        for r in sorted(sel, key=lambda r: (r["line"], r["take"])): print(f"  {r['line']} {r['emo']:<8} take{r['take']} {r['pitch_hz']:>4} {r['wps']:>5} {r['lufs']:>6}")
        p = [r["pitch_hz"] for r in sel]; print(f"  pitch min {min(p)} median {int(np.median(p))} max {max(p)}")

if __name__ == "__main__": {"refs": refs, "takes": lambda: takes(sys.argv[2]), "analyse": lambda: analyse(sys.argv[2])}[sys.argv[1]]()
