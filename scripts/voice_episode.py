#!/usr/bin/env python3
"""One episode with the locked voices (voices/old.json, voices/young.json: Chatterbox, reference clip, exaggeration, cfg_weight, temperature, seed).
General version of voice_final.py: every line is made new (same seed per line, no reused takes). Each line is matched to the locked loudness (-21 LUFS)
with volume gain only (true peak max -1.5 dBTP). Gaps are 0.25 s; a longer one only where the lines file says PAUSE. Silence is the only thing added:
no filter, stretch, pitch shift or cut.

Lines file: one "<number> Y: words" or "<number> O: words" per row (Y = young, O = old); "PAUSE <seconds>" sets the gap after the line above it.

usage (Chatterbox venv): voice_episode.py <lines.txt> <slug> [--limit SECONDS --limit-line N] [--work DIR --budget SECONDS] [--seed LINE=SEED ...]
  -> review/voices/<slug>.mp3, review/voices/<slug>.timings.json
  --limit / --limit-line: exit 2 if lines 1..N (with their pauses) end after SECONDS. The files are still written; nothing is changed to make them fit.
  --seed: another seed for one line (a retake); voice and settings stay. Repeat for more lines.
  --work / --budget: for runs longer than one shell call. Takes made in this run are kept in DIR (outside the repo, named by a hash of words + voice recipe);
  after SECONDS it exits 3 and the same command goes on from there. Start with an empty DIR so every take is new."""
import argparse, hashlib, json, re, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import voice, voice_report

ROOT = voice.ROOT
WHO = {"y": "young", "o": "old"}
GAP = 0.25
TP_MAX = -1.5


def parse(path):
    """Returns (rows of (number, character, words), {number: gap after it})."""
    rows, pauses = [], {}
    for ln in Path(path).read_text().splitlines():
        ln = ln.strip()
        if not ln: continue
        p = re.fullmatch(r"PAUSE\s+(\d+(?:\.\d+)?)", ln); m = re.fullmatch(r"(\d+)\s+([YO])\s*:\s*(.+)", ln, re.I)
        if p and rows: pauses[rows[-1][0]] = float(p.group(1))
        elif m and int(m.group(1)) == len(rows) + 1: rows.append((len(rows) + 1, WHO[m.group(2).lower()], m.group(3).strip()))
        else: sys.exit(f"cannot read line (want '<next number> Y|O: words' or 'PAUSE <seconds>'): {ln!r}")
    if not rows: sys.exit("no lines")
    return rows, pauses


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lines"); ap.add_argument("slug"); ap.add_argument("--limit", type=float); ap.add_argument("--limit-line", type=int); ap.add_argument("--work"); ap.add_argument("--budget", type=float)
    ap.add_argument("--seed", action="append", default=[], metavar="LINE=SEED")
    a = ap.parse_args()
    if not re.fullmatch(r"[\w-]+", a.slug): ap.error("slug: letters, digits, - and _ only")
    rows, pauses = parse(a.lines)
    try: seeds = {int(k): int(x) for k, x in (s.split("=") for s in a.seed)}
    except ValueError: ap.error("--seed wants LINE=SEED")
    if set(seeds) - {r[0] for r in rows}: ap.error("--seed: no such line")
    out = ROOT / f"review/voices/{a.slug}.mp3"; timings = ROOT / f"review/voices/{a.slug}.timings.json"

    import numpy as np, soundfile as sf, torch
    from chatterbox.tts import ChatterboxTTS
    voices = {c: json.loads((ROOT / f"voices/{c}.json").read_text()) for c in WHO.values()}
    model = ChatterboxTTS.from_pretrained(device="cpu")

    if a.budget is not None and not a.work: ap.error("--budget needs --work")
    start = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); refs = {}
        for c, v in voices.items():
            refs[c] = tmp / f"{c}-ref.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ROOT / v["ref_audio"]), "-ac", "1", "-ar", "24000", str(refs[c])], check=True)
        work = Path(a.work) if a.work else tmp; work.mkdir(parents=True, exist_ok=True); files = []
        for n, who, text in rows:
            v = voices[who]; v = dict(v, seed=seeds[n]) if n in seeds else v; key = hashlib.sha256(json.dumps([text, v], sort_keys=True).encode()).hexdigest()[:12]; raw = work / f"raw-{n:02d}-{who}-{key}.wav"
            if not raw.exists():
                if a.budget is not None and time.time() - start > a.budget: print(f"time budget used before line {n}; run the same command again"); sys.exit(3)
                torch.manual_seed(v["seed"])
                w = model.generate(text, audio_prompt_path=str(refs[who]), exaggeration=v["exaggeration"], cfg_weight=v["cfg_weight"], temperature=v["temperature"])
                sf.write(str(raw.with_suffix(".part.wav")), w.squeeze().numpy(), model.sr); raw.with_suffix(".part.wav").rename(raw); print(f"made line {n}", flush=True)
            I, tp = voice_report.lufs(raw); g = round(v["gain_target_lufs"] - I, 2); limited = tp + g > TP_MAX
            if limited: g = round(TP_MAX - tp, 2)
            o = tmp / f"line-{n:02d}-{who}.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"volume={g}dB", "-c:a", "pcm_f32le", str(o)], check=True)
            files.append((n, o, who, text))
            I2, tp2 = voice_report.lufs(o)
            print(f"line {n:>2} {who:<5} {sf.info(str(o)).duration:6.2f} s  gain {g:+.2f} dB  {I2:.1f} LUFS  {tp2:.1f} dBTP{'  (gain held by true peak)' if limited else ''}", flush=True)
        voice.join(files, pauses, GAP, out, timings)

    I, tp = voice_report.lufs(out)
    print(f"{out.name}: {I:.1f} LUFS, true peak {tp:.1f} dBTP{'  OVER -1.5' if tp > TP_MAX else ''}")
    if a.limit is not None:
        data = json.loads(timings.read_text()); n = a.limit_line or len(rows); end = data["lines"][n - 1]["end"]
        end += pauses.get(n, 0.0)
        print(f"lines 1-{n} with pauses: {end:.3f} s (limit {a.limit:g} s): " + (f"OVER by {end - a.limit:.3f} s" if end > a.limit else f"{a.limit - end:.3f} s to spare"))
        if end > a.limit: sys.exit(2)


if __name__ == "__main__":
    main()
