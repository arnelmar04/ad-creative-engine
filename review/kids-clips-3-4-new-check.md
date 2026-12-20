# New Flow clips 3 and 4: check report (read-only; nothing rebuilt)

Source: branch `claude/inspiring-rubin-3pkatv`, `inbox/kids-pocket-microscope/`. Copies (originals untouched) are `review/kids-clip3-new.mp4` and `review/kids-clip4-new.mp4`.

| Uploaded file | Identified as | By |
|---|---|---|
| `341294848_1797809398385508.mp4` | clip 3 | Whisper "Meet TinyLab, the pocket microscope…"; still shows the product on the table |
| `943639793_1797810448081402.mp4` | clip 4 | Whisper "While they hunt for tiny wonders…"; still shows the steaming mug, Juno behind |

Both: H.264 720x1280, 24 fps, 8.000 s video, AAC stereo 48 kHz, 8.043 s audio.

## Audio numbers
| | clip 3 | clip 4 |
|---|---|---|
| Integrated loudness | -22.6 LUFS | -24.0 LUFS |
| LRA | 1.8 LU | 2.5 LU |
| True peak | -7.8 dBTP | -7.8 dBTP |
| Speech start / end (Whisper words) | 0.24 s / 7.48 s | 0.40 s / 7.36 s |
| Pauses over 0.5 s (silencedetect -45 dB, >0.3 s listed) | 3.72-4.28 s (0.56 s) | 2.96-3.47 s (0.51 s) |
| Other silence | 5.69-6.03 (0.34 s, inside "find,"), 7.72-8.04 (end) | 0-0.41 (start), 7.54-8.04 (end) |
| Room level in silent gaps | -75 to -78 dB | -68 to -90 dB |

Whisper word timestamps (whisper-large-v3, Groq):
- Clip 3: Meet 0.24-0.48 | TinyLab, 0.48-1.28 | the 1.28-1.62 | pocket 1.62-1.94 | microscope 1.94-2.48 | for 2.48-2.72 | curious 2.72-3.20 | kids. 3.20-3.64 | Point 4.30-4.50 | it 4.50-4.60 | at 4.60-4.72 | anything 4.72-5.08 | you 5.08-5.26 | find, 5.26-6.08 | and 6.08-6.10 | a 6.10-6.24 | whole 6.24-6.50 | hidden 6.50-6.80 | world 6.80-7.12 | appears. 7.12-7.48
- Clip 4: While 0.40-0.52 | they 0.52-0.72 | hunt 0.72-1.00 | for 1.00-1.14 | tiny 1.14-1.60 | wonders 1.60-2.02 | around 2.02-2.34 | the 2.34-2.50 | house, 2.50-3.48 | you 3.48-3.56 | finally 3.56-4.04 | get 4.04-4.32 | to 4.32-4.48 | enjoy 4.48-4.94 | a 4.94-5.18 | calm, 5.18-5.82 | quiet 5.82-6.52 | cup 6.52-6.86 | of 6.86-7.00 | coffee. 7.00-7.36
  (Whisper stretches "house," to 3.48 s; the audio is silent from 2.96 s.)

## Words versus the locked script (`projects/kids-pocket-microscope/project.json`)
- Clip 3: word for word identical (20/20), including "Point it at anything you find, and a whole hidden world appears."
- Clip 4: word for word identical (20/20).

## check-clips (engine of the work branch, run on a scratch copy with the new clips as lines 3 and 4; nothing written to the repo)
- Line 3: 20 words, 7.6 s, OK; measured speech 7.48 s (93% of clip); 720x1280, 8.04 s; transcript match 1.00.
- Line 4: 20 words, 7.6 s, OK; measured speech 7.13 s (89%); 720x1280, 8.04 s; transcript match 1.00.
- Overall `check-clips: OK`. The only warning is the old one on line 1 (7.6 s vs the 7.6 s cap), unchanged.
- The face-track and framing lines for 3 and 4 are not meaningful for B-roll (no talking face). Clip 4's Haar hits are probably false positives on Juno's hair.

## Tone check (steady tones)
Method: 0.5 s windows, 0.1 s hop, 16384-point FFT, 100-4000 Hz; a line counts if it is a spectral peak at least 10 dB above its neighbourhood (also tried 6 dB) in every window for at least 1.5 s.
- Clip 3: **0 steady tonal lines** (also none at 6 dB).
- Clip 4: **0 steady tonal lines** (also none at 6 dB).
- Sanity check of the method: on the OLD clip 4 it finds the known 294 Hz tone (287 Hz at 16.4 dB and 296 Hz at 11.2 dB, 5.6-7.4 s). It did NOT flag the old clip 3's 131 Hz stack, so this check is weaker for low drones sitting inside the voice range. For the new clip 3 a quiet low drone cannot be fully excluded by this method; the silent gaps (3.7-4.3 s and 7.8-8.0 s) sit at -75 to -78 dB, which shows no audible bed there.
- No music, no tones found; level in gaps is very low.

## Stills (every 0.5 s)
- `review/kids-clip3-new-stills-0.5s.png`, `review/kids-clip4-new-stills-0.5s.png` (labelled, 16 frames each).

### Clip 3
- Product on the table with the leaf and coin at 0.0 s. A hand (light-tan skin, sage sleeve) comes in from the right edge at about 0.5 s, grabs and tilts the product by about 2.0 s, and holds it for the rest of the clip.
- The screen shows the plain leaf from 0.0 to about 4.5 s. It starts to soften at about 5.0 s, blue cells appear at about 5.5 s (first measurable blue at 5.67 s), and the full micro-world (blue cells around the green leaf) is on screen from about 5.75 s to the end (8.0 s).
- That is before "whole hidden world" (6.24-7.12 s) and about 0.5 s after "find," begins (5.26 s). The screen did change (the old rule "no screen change" is not met; the prompt said the screen always shows the glowing leaf).
- The product body, buttons and lens look consistent through the clip. No text seen in the stills. The leaf and coin stay in place.
- Camera is locked off.

### Clip 4
- The still is a wide kitchen, not a foreground mug close-up: Juno seen from behind at the table, mug at left in the foreground, steam rising.
- **Hair, head and face DO appear.** From about 1.0 s a woman's head enters at the top-right edge: hair first at about 1.0 s, then eye, brow, nose and mouth in profile at about 1.4-2.0 s, hair edge until about 2.6 s. See `review/kids-clip4-new-edge-face-crop.png`. This breaks the "no faces" B-roll rule (a partial face, at the frame edge).
- **Arm comes from the right** (the viewer's right), sage-green sleeve, light-tan skin, reaching across at about 0.5-1.0 s.
- Mug: the hand reaches the handle at about 1.4 s and lifts the mug at about 2.0 s. It carries the mug up and out at the top-right by about 4.0 s. Juno stays at the table with the product.
- **Fingers and the handle:** they go through the handle loop. Three fingers curl through the loop with the thumb on top at 1.8-2.2 s (`review/kids-clip4-new-mug-handle-crop.png`). It looks natural. The mug also looks properly shaped at 2.0 s.
- Juno turns her head slightly in the frames but remains seen from behind; no face for her.
- Steam is visible, then drifts off with the mug.

## Verdict for the owner to decide
- Words, length, level and tone check: clean for both.
- Clip 3: picture matches the plan. The micro-world appears at about 5.75 s.
- Clip 4: audio is clean, but the head and face at the top-right edge from about 1.0 to 2.6 s conflict with "no faces / no lips". Needs your decision (accept, crop or punch in past the edge, or regenerate).
