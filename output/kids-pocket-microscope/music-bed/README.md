# Music bed analysis and edit (kids-pocket-microscope)

## Source track analysis (`nastelbom-ukulele-454043.mp3`, 116.53 s)
- **Tempo:** 120.00 BPM (comb fit over 10-105 s: period 0.5000 s). 4/4, **bar = 2.000 s**. Bar lines at 0.050 + 2.000 k s. No drift: local grid offsets 0.048-0.052 s in every 15 s section. (librosa's default beat tracker said 117.5 / 120.2 BPM with large residuals; the comb fit is the one used.)
- **Key:** best chroma match C major (r 0.62; E minor 0.46, C minor 0.39). Harmony is stable: chroma cosine between bars 0.93-0.99, so a bar-aligned cut keeps the harmony (join similarity 0.98, natural neighbour bars 0.99).
- **Structure/energy (mean dB per 4 s):** fade-in 0-8 s (-30 to -16); groove 8-64 s (-15 rising to -12); quieter breakdown 64-72 s (about -18, 6 dB lower); full groove 72-112 s (-12 to -11); ending fade 112-116.5 s.
- **Vocals found (cuts only, no voice separation):** see below.

## Whisper scan of the source (both models, 6 s slices every 3 s; `scan-source-6s-every-3s.json`)
Both models hear the same word:
- **"Hey!"**: slices 27-33 s and 30-36 s, 75-81 s and 78-84 s. Fine scans (1.5-2 s windows) place the hits at **about 32.0-33.0 s** and **about 80.0-81.5 s**.
- **"Oh"**: both models agree from 80.5 s to at least 86 s (backing vocal, fine scan).
- **"Thank you."** (both models) in slices 3-9 s, 63-72 s, and "you" at 111 s. This is the usual Whisper hallucination on quiet or soft music, and word times were inconsistent between the models; treated as possible vocal and avoided.
- Single-model only (not agreed, not treated as a hit): turbo "Oh" at 33-39 s, 48-60 s, 81-87 s, 99-108 s; v3 "Thank you" at 39-48 s and 74-80 s.
- Not completed: the fine scans of 0-12 s, 60-73 s and 108-116.5 s (Groq daily request limit reached, see below).

## The bed (`nastelbom-ukulele-edit.mp3`, 42.000 s, 1.3 MB)
Kept source 9.05-30.05 s + 36.05-57.05 s. The cut 30.05-36.05 s (3 bars) removes the "Hey!" at 32.0-33.0 s. One join, on the bar line, equal-power crossfade 80 ms centred on the join. Beat phase before and after the join is the same (offset difference 2 ms). 20 ms fade-in, 3 s soft fade-out; the engine adds a 1 s fade-in and a 3.5 s fade-out. Nothing before 9.05 s or after 57.05 s is used, so the "Thank you." spans at 3-9 s and 63-72 s and the second "Hey!" are not in it.
Rebuild: `python3 build_bed.py <source.mp3> <out.mp3>` (byte-identical decode).

## Re-scan of the finished bed: NOT COMPLETE
Groq's whisper requests per day are limited to 100 per model; both models were used up (HTTP 429, "try again in 14m24s", one request per 14 minutes). Only 2 of the 28 slices (14 per model) of the bed could be run (`scan-bed-partial-2-of-28.json`). Evidence so far: every sample in the bed comes from source 9.05-30.05 s and 36.05-57.05 s, and the source scan has no agreed word in any slice that lies inside those ranges. That is not the requested proof. To finish: `python3 scan_whisper_slices.py <bed decoded to wav> bedscan 42.03` after the limit resets (it resumes from the saved results).
