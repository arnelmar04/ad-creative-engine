#!/usr/bin/env python3
"""Job 1: Groq whisper-large-v3 word timings for the Swarva dialogue audio, compared word for word with projects/swarva/script.md.
Groq is connected through the network proxy: no Authorization header is sent. Writes projects/swarva/word_times.json."""
import json, re, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; AUDIO = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "inbox/swarva/Swarva dialogue audio v3.mp3")
def call(f):
    for _ in range(5):
        r = subprocess.run(["curl", "-sS", "-m", "120", "https://api.groq.com/openai/v1/audio/transcriptions", "-F", f"file=@{f}", "--form-string", "model=whisper-large-v3", "--form-string", "response_format=verbose_json",
                            "--form-string", "timestamp_granularities[]=word", "--form-string", "language=en", "--form-string", "temperature=0"], capture_output=True, text=True)
        try: j = json.loads(r.stdout)
        except Exception: j = {}
        if "words" in j: return j
        time.sleep(15)
    sys.exit("transcription failed: " + r.stdout[:200])
if __name__ == "__main__":
    j = call(AUDIO); words = [dict(i=i + 1, word=w["word"], start=round(w["start"], 3), end=round(w["end"], 3)) for i, w in enumerate(j["words"])]
    out = dict(source=Path(AUDIO).name, model="whisper-large-v3", text=j["text"].strip(), duration=j.get("duration"), words=words)
    (ROOT / "projects/swarva/word_times.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(f'{"#":>3} {"word":<14}{"start":>7}{"end":>7}')
    for w in words: print(f'{w["i"]:>3} {w["word"]:<14}{w["start"]:>7.2f}{w["end"]:>7.2f}')
    print("\nTEXT:", out["text"])
