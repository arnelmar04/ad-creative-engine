# Clip 4 voice-match samples (DSP only, samples; nothing in the build changed)
All files: clip 4 cropped picture (video stream copied), audio re-processed with the same chain as the v3/v4 line 4 (acompressor 2:1 at -18 dB, gain to -14 LUFS, alimiter ceiling -1.5 dB).
- original: no pitch change (reference, level-matched)
- V1: ffmpeg rubberband pitch +1.9 st, formant=preserved, quality pitch
- V2: V1 + highshelf f=4 kHz, -2 dB
- V3: rubberband +1.0 st, formant preserved
Spectrograms: spectrograms-orig-V1-V2-V3.png (top to bottom). Metrics: metrics.py.
