#!/usr/bin/env python3
"""Record one audio-only episode with the locked voices (voices/old.json, voices/young.json: Chatterbox, reference clip, exaggeration, cfg_weight, temperature, seed).
A general version of voice_final.py: every line is generated (no reused takes), nothing is hardcoded.

  usage (Chatterbox venv): voice_episode.py <lines.txt> <slug> [--gap 0.25] [--max-seconds 58]

lines.txt: one line per row, "[N] Y: words" or "[N] O: words" (Y = young, O = old; the number is optional). End a row with "[PAUSE s]" for a longer gap after it.
Each line gets a plain volume gain to the locked loudness (gain_target_lufs, -21 LUFS), limited so the true peak stays at or below -1.5 dBTP (no limiter, no compression).
Silence is the only thing added when joining (default gap 0.25 s). No filter, no time-stretch, no pitch shift. If the total is over --max-seconds nothing is written and the overshoot is reported.
Writes review/voices/<slug>.mp3 and review/voices/<slug>.timings.json (same format as timings.json). Scratch wavs go outside the repo (VOICE_SCRATCH, default a temp folder)."""
import argparse, json, os, re, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import voice, voice_report
ROOT = voice.ROOT; WHO = {"Y": "young", "O": "old"}; TP_MAX = -1.5

def parse(path):
    rows = []
    for raw in Path(path).read_text().splitlines():
        if not raw.strip(): continue
        m = re.match(r"^\s*(?:(\d+)\s+)?([YO])\s*:\s*(.+?)\s*$", raw)
        if not m: sys.exit(f"cannot read line: {raw!r} (expected '[N] Y: words' or '[N] O: words')")
        text, pause = m.group(3), None; p = re.search(r"\s*\[PAUSE\s+([\d.]+)\]\s*$", text)
        if p: pause = float(p.group(1)); text = text[:p.start()]
        rows.append((int(m.group(1)) if m.group(1) else len(rows) + 1, WHO[m.group(2)], text, pause))
    return rows

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("lines"); ap.add_argument("slug"); ap.add_argument("--gap", type=float, default=0.25); ap.add_argument("--max-seconds", type=float, default=58.0); a = ap.parse_args()
    import soundfile as sf, torch
    from chatterbox.tts import ChatterboxTTS
    rows = parse(a.lines); V = {c: json.loads((ROOT / f"voices/{c}.json").read_text()) for c in {r[1] for r in rows}}
    tmp = Path(os.environ.get("VOICE_SCRATCH") or tempfile.mkdtemp(prefix="episode-")); tmp.mkdir(parents=True, exist_ok=True)
    m = ChatterboxTTS.from_pretrained(device="cpu"); refs = {}
    for c, v in V.items():
        refs[c] = tmp / f"{c}-ref.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ROOT / v["ref_audio"]), "-ac", "1", "-ar", "24000", str(refs[c])], check=True)
    files, pauses, texts = [], {}, {}
    for n, who, text, pause in rows:
        v = V[who]; raw = tmp / f"raw-{n:02d}.wav"; torch.manual_seed(v["seed"])
        w = m.generate(text, audio_prompt_path=str(refs[who]), exaggeration=v["exaggeration"], cfg_weight=v["cfg_weight"], temperature=v["temperature"]); sf.write(str(raw), w.squeeze().numpy(), m.sr)
        I0, tp0 = voice_report.lufs(raw); g = round(v["gain_target_lufs"] - I0, 2); lim = tp0 + g > TP_MAX
        if lim: g = round(TP_MAX - tp0, 2)
        o = tmp / f"line-{n:02d}.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"volume={g}dB", "-c:a", "pcm_f32le", str(o)], check=True)
        files.append((n, o, who, text)); texts[n] = text
        if pause is not None: pauses[n] = pause
        print(f"line {n} {who}: gain {g:+.2f} dB{' LIMITED by -1.5 dBTP' if lim else ''}", flush=True)
    total = sum(sf.info(str(f[1])).duration for f in files) + sum(pauses.get(f[0], a.gap) for f in files[:-1])
    if total > a.max_seconds: sys.exit(f"TOO LONG: {total:.2f} s, {total - a.max_seconds:.2f} s over the {a.max_seconds} s limit. Nothing written.")
    out = ROOT / f"review/voices/{a.slug}.mp3"; voice.join(files, pauses, a.gap, out, ROOT / f"review/voices/{a.slug}.timings.json")
    rs = voice_report.analyse([f[1] for f in files], texts)
    for r, f in zip(rs, files): r["who"] = f[2]
    med = voice_report.flag(rs); voice_report.table(rs, med); json.dump(dict(lines=rs, scratch=str(tmp)), open(tmp / "report.json", "w"))

if __name__ == "__main__": main()
