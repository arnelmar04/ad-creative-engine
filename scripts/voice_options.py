#!/usr/bin/env python3
"""Make reference-voice OPTIONS (3 per character): design a short synthetic reference clip with the VoiceDesign model, then clone the character's lines
(default 14 to 19) from it with the Base model, so you can hear whether the clone stays the same person. Writes review/voices/options/<ID>-ref.mp3,
<ID>-lines.mp3 and voices/options/<ID>.json (description, seed, ref_text; no audio). Previews only."""
import json, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import voice, voice_report
ROOT = voice.ROOT
DESC = {"OLD": "man in his 70s, warm, wise, gentle and thoughtful, clear natural voice, only slightly deep, normal pace, American English",
        "YOUNG": "man about 20, natural medium pitch, not boyish, genuinely curious and attentive, relaxed, normal pace, American English"}
REF_TEXT = {"OLD": "I have lived long enough to know that the simple answers are usually the ones worth keeping. Let me tell you why.",
            "YOUNG": "I always wondered about that. Why would anyone choose it? I would like to understand it properly."}
SEEDS = {"A": 7, "B": 21, "C": 42}


def mp3(wav, out, kbps=96):
    out.parent.mkdir(parents=True, exist_ok=True); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-ac", "1", "-c:a", "libmp3lame", "-b:a", f"{kbps}k", str(out)], check=True)


def main(lines_file, only):
    rows = voice.parse_dialogue(lines_file); od = ROOT / "review/voices/options"; (ROOT / "voices/options").mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="voice-opt-"))
    design = voice.load_model(voice.MODEL); refs = {}
    for ch in ("OLD", "YOUNG"):
        for k, seed in SEEDS.items():
            oid = f"{ch}-{k}"; w = scratch / f"{oid}-ref.wav"; print(f"design {oid} (seed {seed})")
            voice.speak(design, DESC[ch], seed, REF_TEXT[ch], w); mp3(w, od / f"{oid}-ref.mp3"); refs[oid] = ch
            (ROOT / "voices/options" / f"{oid.lower()}.json").write_text(json.dumps(dict(model=voice.MODEL, clone_model=voice.CLONE, description=DESC[ch], seed=seed, clone_seed=7, ref_audio=f"review/voices/options/{oid}-ref.mp3", ref_text=REF_TEXT[ch]), indent=1) + "\n")
    del design
    base = voice.load_model(voice.CLONE); allrep = []
    for oid, ch in refs.items():
        v = json.loads((ROOT / "voices/options" / f"{oid.lower()}.json").read_text()); prompt = voice.ref_prompt(base, v); files = []; wavs = []
        for n, (who, text) in enumerate(rows, 1):
            if n not in only or who != ch.lower(): continue
            print(f"{oid} line {n}"); o = scratch / f"line-{n:02d}-{oid.lower()}.wav"; voice.speak(base, None, 7, text, o, prompt); files.append((n, o, who, text)); wavs.append(o)
        voice.join(files, {}, 0.6, od / f"{oid}-lines.mp3", scratch / f"{oid}-timings.json")
        texts = {n: t for n, (w, t) in enumerate(rows, 1)}; rs = voice_report.analyse(wavs, texts); med = voice_report.flag(rs); print(oid); voice_report.table(rs, med)
        ref_p = voice_report.f0(__import__("soundfile").read(str(scratch / f"{oid}-ref.wav"), dtype="float32")[0], 24000)[0]; print(f"  reference pitch {ref_p:.0f} Hz")
    print("scratch (wavs, not in repo):", scratch)


if __name__ == "__main__":
    main(sys.argv[1], {int(x) for x in sys.argv[2].split(",")})
