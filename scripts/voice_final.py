#!/usr/bin/env python3
"""All 23 lines of "Why a manger?" with the locked voices (voices/old.json, voices/young.json: Chatterbox, reference clip, exaggeration, cfg_weight, seed).
YOUNG lines 1, 9, 15, 17, 19 reuse the approved takes (same locked recipe, made earlier); every other line is made now. Each line is matched to the locked loudness (-21 LUFS) with
volume gain only (true peak max -1.5 dBTP). Gaps: 0.3 s, 1 s after lines 4, 14, 15, 2 s after line 18. Silence is the only thing added. No filter, stretch or pitch shift.
usage (Chatterbox venv): voice_final.py <lines.txt>   -> review/voices/conversation-preview.mp3, review/voices/timings.json"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import voice, voice_report
import numpy as np, soundfile as sf, torch
from chatterbox.tts import ChatterboxTTS
ROOT = voice.ROOT; SC = Path("/tmp/claude-0/s/787991654503/scratchpad/voice"); FIN = SC / "final"; FIN.mkdir(exist_ok=True)
OLD_WORDS = {2: "Good question. Where would you expect a king to be born?", 10: "Think about it. If someone falls into a deep pit, can you help by shouting from the top?", 18: "Let me ask you. Why do you think he chose the lowest place?"}
REUSE = {1: SC / "kk/young-line-01.wav", 9: SC / "kk/young-line-09.wav", 15: SC / "cb/line-15-young-higher.wav", 17: SC / "cb/line-17-young-higher.wav", 19: SC / "cb/line-19-young-higher.wav"}
PAUSE = {4: 1.0, 14: 1.0, 15: 1.0, 18: 2.0}

def main(lines_file):
    rows = voice.parse_dialogue(lines_file); rows = [(w, OLD_WORDS.get(n, t)) for n, (w, t) in enumerate(rows, 1)]; texts = {n: t for n, (w, t) in enumerate(rows, 1)}
    L = {c: json.loads((ROOT / f"voices/{c}.json").read_text()) for c in ("old", "young")}; TI = L["old"]["gain_target_lufs"]; m = ChatterboxTTS.from_pretrained(device="cpu"); refs = {}
    for c, v in L.items():
        refs[c] = FIN / f"{c}-ref.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ROOT / v["ref_audio"]), "-ac", "1", "-ar", "24000", str(refs[c])], check=True)
    files = []; gains = {}
    for n, (who, text) in enumerate(rows, 1):
        if n in REUSE: raw = REUSE[n]
        else:
            v = L[who]; raw = FIN / f"raw-{n:02d}-{who}.wav"; torch.manual_seed(v["seed"])
            w = m.generate(text, audio_prompt_path=str(refs[who]), exaggeration=v["exaggeration"], cfg_weight=v["cfg_weight"], temperature=v["temperature"]); sf.write(str(raw), w.squeeze().numpy(), m.sr)
        I0, tp0 = voice_report.lufs(raw); g = round(TI - I0, 2); lim = tp0 + g > -1.5
        if lim: g = round(-1.5 - tp0, 2)
        o = FIN / f"line-{n:02d}-{who}.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"volume={g}dB", "-c:a", "pcm_f32le", str(o)], check=True)
        files.append((n, o, who, text)); gains[n] = (g, lim, n in REUSE); print(f"line {n} {who}{' (approved take reused)' if n in REUSE else ''}: gain {g:+.2f} dB{' LIMITED by -1.5 dBTP' if lim else ''}", flush=True)
    voice.join(files, PAUSE, 0.3, ROOT / "review/voices/conversation-preview.mp3", ROOT / "review/voices/timings.json")
    rs = voice_report.analyse([f[1] for f in files], texts)
    for r in rs: r["who"] = rows[r["line"] - 1][0]
    med = voice_report.flag(rs); voice_report.table(rs, med); json.dump(dict(lines=rs, medians=med, gains={k: v for k, v in gains.items()}), open(FIN / "report.json", "w"))

if __name__ == "__main__": main(sys.argv[1])
