# kids-pocket-microscope review v3 (no-music built; music version NOT built). Awaiting your decision.

Built in a scratch checkout of `claude/inspiring-rubin-3pkatv`. Approved render (6e5ae3e) and `output/kids-pocket-microscope/final/` untouched. No generation, no MCP, no keys, no merge, `inbox --confirm` held.

Files: `review/kids-pocket-microscope-review-v3-nomusic.mp4`, `-contact-1s.png`, `-endhold.png`, `-project.json` (full config used), `-engine.diff` (the one engine change).

## 1. Same detail as the approved video
Clips 3 and 4 go through the same engine path and config as every other clip: same scale/fps, no per-clip grade, no fades or transitions at joins (hard joins, as approved), same caption style (Fredoka, white with brown outline, bounce pop, yellow highlight, 58 px, max 4 words), same price card and end-card text, push-in and glow on the end hold, "Concept ad. Fictional product." in the end hold, sparkles still OFF. Re-timed to the new words: captions (clip 4 "calm" and "quiet" set from the voice energy), the clip 3 shine sweep (13.60-14.20 s, mask fits the new clip, outside-mask change 0), the 8 sound cues (13.60, 18.95, 22.88, 32.39, 33.65, 34.41, 35.45, 37.17 s; all -18.0 dB under the voice; first one dips 0.06 ms), the line 5 elements (price card etc. follow the words).
- Clip 4 crop: your tested 585x1040 at x=55,y=240 (pre-cropped file); the engine's old crop (zoom 1.1) removed.
- Nothing could not be applied the same way, with one note: the approved clips 3 and 4 had no zoom/punch-in either (punch-ins exist only on lines 1 and 2), so there was nothing to copy there.

## 2. Equal volume (speech only, per line)
| line | before (raw clip) | after (final voice) | limiter gain reduction |
|---|---|---|---|
| 1 | -21.4 LUFS | -13.5 | 1.13 dB |
| 2 | -18.7 | -13.7 | 0.00 dB |
| 3 | -22.3 | -14.0 | 2.35 dB |
| 4 | -24.1 | -13.5 | 1.76 dB |
| 5 | -17.7 | -13.8 | 0.00 dB |
Spread after: **0.5 LU** (limit 1 LU). Worst gain reduction **2.35 dB** (stop limit 3 dB, unchanged).
Method: gain to -14 LUFS per line (as before), plus a **gentle compressor on line 4 only** (2:1, threshold -18 dB, attack 5 ms, release 80 ms) before the gain. Without it line 4 needed +10.2 dB, its peaks (-7.8 dBFS) went 3.9-4.4 dB over the ceiling (over the 3 dB limit), and equal volume and the limit could not both be met. With it line 4 needs +11.2 dB and needs only 1.76 dB of limiting.
**This needed a small engine change:** an optional `audio.line_compress` setting in `scripts/adv/video.py` (`level_filter`). Without the key, nothing changes. **Byte check on the five older projects (ai-ad-portfolio, brief-to-ad, v2, v3, v4): logs identical, 2092 output files byte-identical** (paths in list and harness files normalised). The `docs/effects-library.md` status row and the studio manifest print are still to do when you approve the engine change (not done in this scratch run).

## 3. End hold
3.0 s to 3.5 s (`end_hold_seconds`). Total **40.167 s** (approved: 40.200 s). `duration_range` not changed; the report passes (40-50 s).

## 5. Loudness / peak (no-music)
-13.8 LUFS (approved -13.8), true peak -1.4 dBTP (approved -1.5; the limit you set is -1.0, so it passes), LRA 2.6 LU, 1080x1920, 30 fps. `report` PASS, safe-zone PASS, 35 caption groups, no graphic touches the face zone.

## 4. Music version: NOT BUILT. I cannot find the replacement track
Searched: the project config (`audio.music_bed_off.file_unused`, `_music_note`), `assets/kids-pocket-microscope/music/`, every remote branch for audio files, `inbox/`, the status note and the git log for music/ukulele/track messages.
- The only music file anywhere is `assets/kids-pocket-microscope/music/nastelbom-ukulele-454043.mp3` (3,729,031 bytes, 116.5 s), added in commit 79f19d4 on `claude/inspiring-rubin-3pkatv`. That is the old track you told me not to use. No other audio file was uploaded after it (the last upload commit a3c9058 holds only the two video clips).
- I have no record of an earlier request to replace it with an instrumental ukulele track, and no replacement file exists, so there is no candidate to list. I did not use the old track and did not guess.
**To get the music version I need from you:** (1) the replacement file in the repo, e.g. `assets/kids-pocket-microscope/music/<name>.mp3` (or .wav), instrumental only, **at least 41 s long** (more is fine), under 25 MB; and (2) its license record: **title, artist, source URL, license, attribution text**. I will write the record from what you give me and will not guess any field. Then I will: check it with both Whisper models in 6 s slices every 3 s (reject on agreed real words), measure the 200 Hz to 4 kHz energy during the words, and build the bed at about 18 dB under the voice, ducked under every word, 1 s fade in, 2 s fade out, trimmed to 40.167 s, loudness near -14 LUFS and true peak at or below -1.0 dBTP. The no-music version stays the main one until then.

## Not checked / open
Likeness, voice, music and footage rights; $29.99, free shipping and 30-day returns UNVERIFIED; the coffee line is a dramatization; sound-file rights are only "stated by the bundled CREDITS.md"; `OFL.txt` missing; PR #42 unmerged; clip 4 is cropped 81% and upscaled 1.85x (softer).
