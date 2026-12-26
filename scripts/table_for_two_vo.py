#!/usr/bin/env python3
"""Place the approved takes (assets/table-for-two/voiceover/takes/) at the video's start times. Generates nothing.
Silence is the only thing added: no gain, filter, stretch or pitch change. Writes voiceover.wav, .mp3 (48 kHz mono) and .timings.json."""
import json, subprocess, sys
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parents[1] / "assets/table-for-two/voiceover"
SR, TOTAL = 48000, 28.0
STARTS = [1.0, 7.0, 12.0, 16.0, 23.0]
TEXT = ["I used to wait for someone to give me this.", "To walk through that door.", "Then I stopped waiting.", "So I bought it myself.", "Best yes I ever said."]


def main():
    mix = np.zeros(int(TOTAL * SR), np.float32); rows = []
    for n, (start, text) in enumerate(zip(STARTS, TEXT), 1):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(OUT / f"takes/line-{n}.wav"), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32); a = int(start * SR); end = (a + len(x)) / SR
        slot_end = STARTS[n] if n < len(STARTS) else TOTAL
        if end > slot_end: sys.exit(f"line {n} ends at {end:.2f} s, past its slot ({slot_end} s)")
        mix[a:a + len(x)] = x; rows.append(dict(line=n, text=text, start=start, end=round(end, 3), slot_end=slot_end))
    wav = OUT / "voiceover.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s24le", str(wav)], input=mix.tobytes(), check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-c:a", "libmp3lame", "-b:a", "192k", str(OUT / "voiceover.mp3")], check=True)
    (OUT / "voiceover.timings.json").write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    main()
