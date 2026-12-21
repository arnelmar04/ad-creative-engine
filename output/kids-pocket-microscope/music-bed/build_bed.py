"""Builds nastelbom-ukulele-edit.mp3 from nastelbom-ukulele-454043.mp3 by CUTS ONLY (no voice separation).
Grid: 120.00 BPM, bar = 2.000 s, bar lines at 0.050 + 2.000*k s. Kept: src 9.05-30.05 s and 36.05-57.05 s (the 'Hey!' at ~32.0-33.0 s lies in the cut
30.05-36.05 s = 3 bars). Join on the bar line, equal-power crossfade of 80 ms centred on the join (lengths preserved: 42.000 s). 20 ms fade-in, 3 s soft fade-out."""
import numpy as np, soundfile as sf, subprocess, sys
src, out = sys.argv[1], sys.argv[2]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ar", "44100", "-ac", "2", "/tmp/_src.wav"], check=True)
x, sr = sf.read("/tmp/_src.wav")
S = lambda a, b: x[int(round(a * sr)):int(round(b * sr))]
A0, A1, B0, B1, X = 9.05, 30.05, 36.05, 57.05, 0.04
A = S(A0, A1 + X).copy(); B = S(B0 - X, B1).copy(); n = int(2 * X * sr)
w = np.linspace(0, 1, n)[:, None]
bed = np.concatenate([A[:-n], A[-n:] * np.cos(w * np.pi / 2) + B[:n] * np.sin(w * np.pi / 2), B[n:]])
fo = int(3 * sr); bed[-fo:] *= (np.cos(np.linspace(0, np.pi / 2, fo)) ** 2)[:, None]
fi = int(0.02 * sr); bed[:fi] *= np.linspace(0, 1, fi)[:, None]
sf.write("/tmp/_bed.wav", bed, sr, subtype="PCM_24")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/_bed.wav", "-c:a", "libmp3lame", "-b:a", "256k", "-ar", "44100", out], check=True)
print("bed", len(bed) / sr, "s")
