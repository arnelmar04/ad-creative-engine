#!/usr/bin/env python3
"""Voice helper: new voices with Qwen3-TTS 1.7B VoiceDesign (code and weights Apache-2.0). Previews only. Never touches avatar or Flow clip audio.

One voice:   python3 scripts/voice.py --name old --desc "old man in his 70s, deep, ..." --text "Hello." [--seed 7] [--out review/voices/old.wav]
A dialogue:  python3 scripts/voice.py --dialogue lines.txt [--only 1,6,18,19] [--join review/voices/conversation-preview.mp3 --timings review/voices/timings.json]
             (lines.txt: one line per row, "CHARACTER: words"; each character needs voices/<character>.json, the model loads once)

A voice is locked in voices/<name>.json: model, description, seed (and, once a reference is picked, ref_audio = a small synthetic mp3, ref_text, clone_model). No weights.
With a reference every line is cloned from it with the Base model, so the character stays the same person; without one the voice is designed per line. Same name later = same description and seed;
a different --desc or --seed for a locked name stops with an error (delete the file to design a new voice).
No time-stretch, no pitch shift, no filter, no loudness change: the audio is exactly what the model makes. Silence is the only thing added when joining.
Needs: pip install qwen-tts "setuptools<81" soundfile in a venv OUTSIDE the repo, and ffmpeg. Weights stay outside the repo (HF_HOME, or VOICE_MODEL=<folder>).
"""
import argparse, json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign"      # designs a voice from a description (used once per character, for the reference clip)
CLONE = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"             # clones every line from the reference clip, so the character stays the same person (Apache-2.0)
LANG = "English"
VDIR = ROOT / "voices"


def lock(name, desc, seed):
    """Create or read voices/<name>.json. Returns (description, seed)."""
    f = VDIR / f"{name.lower()}.json"
    if f.exists():
        v = json.loads(f.read_text())
        if (desc and desc != v["description"]) or (seed is not None and seed != v["seed"]):
            sys.exit(f"voice '{name}' is locked in {f.relative_to(ROOT)} (description and seed cannot change; delete the file to design a new voice)")
        return v["description"], v["seed"]
    if not desc: sys.exit(f"no voice '{name}' yet: give --desc (and optionally --seed)")
    seed = 7 if seed is None else seed
    VDIR.mkdir(exist_ok=True); f.write_text(json.dumps(dict(model=MODEL, description=desc, seed=seed), indent=1) + "\n")
    print(f"locked voice {name}: {f.relative_to(ROOT)}")
    return desc, seed


def load_model(which=MODEL):
    import torch
    from qwen_tts import Qwen3TTSModel
    t = time.time(); m = Qwen3TTSModel.from_pretrained(which, device_map="cpu", dtype=torch.float32)
    print(f"model loaded in {time.time() - t:.1f} s", flush=True); return m


def ref_prompt(model, v):
    """Voice-clone prompt from the locked reference clip (voices/<name>-ref.mp3, decoded to a temporary wav)."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        w = Path(d) / "ref.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ROOT / v["ref_audio"]), "-ac", "1", str(w)], check=True)
        return model.create_voice_clone_prompt(ref_audio=str(w), ref_text=v["ref_text"])


def speak(model, desc, seed, text, out, prompt=None):
    import torch, soundfile as sf
    torch.manual_seed(seed)
    t = time.time()
    wavs, sr = model.generate_voice_clone(text=text, language=LANG, voice_clone_prompt=prompt) if prompt is not None else model.generate_voice_design(text=text, instruct=desc, language=LANG)
    took = time.time() - t
    out.parent.mkdir(parents=True, exist_ok=True); sf.write(str(out), wavs[0], sr)
    dur = len(wavs[0]) / sr; I, tp = loudness(out)
    print(f"  {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}: {dur:.2f} s | {took / dur * 10:.1f} s per 10 s of audio | {I:.1f} LUFS | true peak {tp:.1f} dBTP | seed {seed}", flush=True)
    return dict(file=str(out), duration_s=round(dur, 3), seconds_taken=round(took, 1), s_per_10s=round(took / dur * 10, 1), lufs=I, true_peak_dbtp=tp, seed=seed)


def loudness(f):
    s = subprocess.run(["ffmpeg", "-nostats", "-i", str(f), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; s = s[s.rindex("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", s).group(1))


def parse_dialogue(f):
    rows = []
    for ln in Path(f).read_text().splitlines():
        if not ln.strip(): continue
        m = re.match(r"\s*(?:\d+\s+)?([A-Za-z][\w ]*?)\s*:\s*(.+)$", ln)
        if not m: sys.exit(f"cannot read line (want CHARACTER: words): {ln!r}")
        rows.append((m.group(1).strip().lower(), m.group(2).strip()))
    return rows


def join(files, pauses, default_gap, out, timings):
    """Silence only: concatenate the wavs with gaps. Writes the mp3 and timings.json (start and end of every line, in seconds)."""
    import soundfile as sf, numpy as np
    sr0, chunks, t, tim = None, [], 0.0, []
    for i, (n, f, who, text) in enumerate(files):
        x, sr = sf.read(str(f), dtype="float32"); sr0 = sr0 or sr
        assert sr == sr0
        tim.append(dict(line=n, character=who, text=text, start=round(t, 3), end=round(t + len(x) / sr, 3))); chunks.append(x); t += len(x) / sr
        if i < len(files) - 1:
            g = pauses.get(n, default_gap); chunks.append(np.zeros(int(round(g * sr)), np.float32)); t += int(round(g * sr)) / sr
    tmp = out.with_suffix(".join.wav"); sf.write(str(tmp), np.concatenate(chunks), sr0)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-c:a", "libmp3lame", "-b:a", "192k", str(out)], check=True); tmp.unlink()
    Path(timings).write_text(json.dumps(dict(file=out.name, total_s=round(t, 3), lines=tim), indent=1) + "\n")
    print(f"joined {len(files)} lines: {t:.1f} s -> {out.relative_to(ROOT)} (+ {Path(timings).name})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name"); ap.add_argument("--desc"); ap.add_argument("--text"); ap.add_argument("--seed", type=int); ap.add_argument("--out")
    ap.add_argument("--dialogue"); ap.add_argument("--only", help="line numbers to make, e.g. 1,6,18,19"); ap.add_argument("--outdir", default="review/voices")
    ap.add_argument("--join"); ap.add_argument("--timings", default="review/voices/timings.json")
    ap.add_argument("--gap", type=float, default=0.3); ap.add_argument("--pause", default="", help="longer pause after a line, e.g. 4=1,14=1,15=1,18=2")
    a = ap.parse_args()
    if a.dialogue:
        rows = parse_dialogue(a.dialogue); only = {int(x) for x in a.only.split(",")} if a.only else None
        chars = {}
        for who in {r[0] for r in rows}: chars[who] = lock(who, None, None)
        full = {w: json.loads((VDIR / f"{w}.json").read_text()) for w in chars}; models = {}; prompts = {}
        for w, v in full.items():
            m = v.get("clone_model") if v.get("ref_audio") else v["model"]
            models.setdefault(m, None)
        for m in models: models[m] = load_model(m)
        for w, v in full.items():
            if v.get("ref_audio"): prompts[w] = ref_prompt(models[v["clone_model"]], v)
        files, rep = [], []
        for n, (who, text) in enumerate(rows, 1):
            if only and n not in only: continue
            print(f"line {n} {who.upper()}: {text}"); o = ROOT / a.outdir / f"line-{n:02d}-{who}.wav"
            mdl = models[full[who]["clone_model"] if full[who].get("ref_audio") else full[who]["model"]]
            rep.append(dict(line=n, character=who, **speak(mdl, *chars[who], text, o, prompts.get(who)))); files.append((n, o, who, text))
        tot = sum(r["duration_s"] for r in rep); sec = sum(r["seconds_taken"] for r in rep)
        print(f"done: {len(rep)} lines, {tot:.1f} s of audio, {sec:.0f} s taken ({sec / tot * 10:.1f} s per 10 s)")
        if a.join:
            join(files, {int(k): float(v) for k, v in (p.split("=") for p in a.pause.split(",") if p)}, a.gap, ROOT / a.join, ROOT / a.timings)
    else:
        if not (a.name and a.text): ap.error("give --name and --text, or --dialogue")
        desc, seed = lock(a.name, a.desc, a.seed); model = load_model()
        speak(model, desc, seed, a.text, ROOT / (a.out or f"review/voices/{a.name.lower()}.wav"))


if __name__ == "__main__":
    main()
