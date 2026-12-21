# kids-pocket-microscope review render v2 (new clips 3 and 4, no music). REVIEW FILE, awaiting approval.

Built in a scratch checkout of `claude/inspiring-rubin-3pkatv` with the engine unchanged (no engine edit, so no byte check needed). The approved render (6e5ae3e) and `output/kids-pocket-microscope/final/` are untouched. `inbox --confirm` was not needed or used: the clips were placed straight into the scratch `assets/.../clips/`.

Files: `review/kids-pocket-microscope-review-v2.mp4`, `-contact-1s.png`, `-clip3-screen-change.png`, `-config.diff` (the exact project.json changes).

## Inputs
- Clip 3 = `kids-clip3-new.mp4` (Whisper: 20/20 words identical to the script). Clip 4 = `kids-clip4-new-cropped.mp4` (585x1040 at x=55,y=240, 1080x1920). Clips 1, 2, 5 unchanged.
- The engine had its own clip 4 crop (`crop: {"4": zoom 1.1, anchor left/center}`). **Removed** (set to `{}`) because the new file is already cropped.
- Config changes: crop removed; the 8 cue times moved; two caption onsets for clip 4 overridden (see below).

## Result
| | approved render | v2 |
|---|---|---|
| Duration | 40.200 s | **39.667 s** (1190 frames, 30 fps, 1080x1920) |
| Integrated loudness | -13.8 LUFS | **-13.9 LUFS** |
| True peak | -1.5 dBTP | **-1.4 dBTP** |
| Line offsets (s) | 0, 6.667, 13.567, 21.5, 29.167 | 0, 6.667, 13.567, 21.267, 28.633 |

## Warnings (decisions for you)
1. **Limiter over its limit on line 4:** gain reduction **4.39 dB** (stop limit 3 dB). Line 4's new clip is quiet (-24 LUFS) with high peaks (-7.8 dBTP), so it needs +10.7 dB. Other lines: 1.13, 0.00, 2.35, 0.00 dB. The engine prints "OVER LIMIT: STOP" but continued; I did not change the limit. Options: cap line 4's gain so GR is 3 dB (line 4 about 1.4 dB quieter), or accept 4.4 dB. Not done.
2. **True peak -1.4 dBTP** is 0.1 dB above the -1.5 ceiling of the approved render (the report's own max is -1.0, so it passes that check).
3. **`report` says FAIL: duration 39.667 s is under the 40-50 s range** in `duration_range`. The new clips 3 and 4 are shorter (speech ends sooner), so the total fell by 0.533 s. I did not change the range or pad the video.
4. The first cue shows "dipped 0.06 ms" (a negligible dip); all 8 cues are -18.0 dB under the local voice peak.
5. check-clips: only the old line 1 warning (7.6 s at the cap), unchanged.
6. The picture on screen changes to the micro-world at about 18.4-19.2 s (clip 3 at 5.0-5.8 s), before "whole hidden world" (19.8-20.6 s); "and" is on screen at 19.6 s when the micro-world is already full.

## Caption timing against the spoken words
- Captions use the per-clip Whisper word starts (offset + start - trim_in). Clip 3: 20 of 20 words, caption minus Whisper start = 0.00 s for all words. Clip 4: 18 of 20 at 0.00 s.
- Checked against the voice energy: first words land -0.07 s (Meet), +0.10 s (Point, after the 0.56 s gap), +0.03 s (While), -0.04 s (you, after "house,").
- **Two clip 4 words fixed:** Whisper gave "calm," 5.48-6.66 s and "quiet" a 0.02 s slot at 6.66 s, which would have shown "quiet" 0.5 s late. From the voice energy I set "calm" to clip 5.36 s (timeline 26.293) and "quiet" to clip 6.14 s (timeline 27.074; the 0.2 s gap is at 5.9-6.1 s). "cup" at 27.61 s matches its energy onset (clip 6.68 s).
- Captions on screen from frame 0, active word highlighted in yellow, none outside the safe zone.

## Sound cues (re-timed; timeline seconds)
| cue | old | new | anchored to |
|---|---|---|---|
| clip 3 shine sweep (shing) | 13.667 | **13.600** | sweep start (clip 3 t 0.2 s, product at rest) |
| clip 3 shimmer | 19.367 | **18.950** | first micro-world cells on the screen (clip 3 t 5.55 s) |
| clip 4 cup clink | 26.517 | **22.883** | mug leaves the table (clip 4 t 1.95 s) |
| price pop | 32.927 | **32.394** | moves with line 5 (-0.533 s) |
| free shipping pop | 34.187 | **33.654** | same |
| 30-day pop | 34.947 | **34.414** | same |
| button click + chime | 35.987 | **35.454** | same |
| end hold shing | 37.700 | **37.167** | end hold + 0.5 s |
The new anchors for the shimmer and the clink are my choice; tell me if you want them elsewhere.

## Shine sweeps
- Clip 3 sweep at 13.60-14.20 s: the mask fits the new clip (same start frame); outside the mask max change 0; mask IoU 0.994 (first) and 0.969 (last) against the middle frame; a hand enters at the right edge only at the end of the sweep.
- End sweep at 37.17-37.77 s: outside the mask max change 0. Sweeps remain faint (same colour as the faceplate).

## Safe zone
PASS: every graphic inside the safe box, nothing touches the face zone, 35 caption groups.

## Not checked / still open
Likeness, voice, music, footage rights; $29.99, free shipping and 30-day returns are UNVERIFIED; the coffee line is a dramatization; the AI clips' audio is the generated clip audio, not a real customer. Clip 4 is cropped 81% and upscaled 1.85x (softer). Sound-file rights are only "stated by the bundled CREDITS.md". `OFL.txt` still missing. PR #42 unmerged. Music off.
