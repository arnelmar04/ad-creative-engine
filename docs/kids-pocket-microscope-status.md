# kids-pocket-microscope: status note

## Update (final no-music build, review v4 approved)
- Approved by the owner: review v4 no-music ("the video is good"). The final `output/kids-pocket-microscope/final/kids-pocket-microscope.mp4` is rebuilt from the v4 config and is byte-identical to review v4 (sha256 a5980e0420951737877f8a11849df6a9302ad1eb37d96f9c09b7dad8d61fefc1). The previous render stays in git history (6e5ae3e).
- New clip 3 (`line-3.mp4`), clip 4 pre-cropped (585x1040 at x=55, y=240, `line-4.mp4`), caption top y 1360 on all clips, end hold 3.5 s (40.167 s), 8 cues re-timed, `audio.line_compress` for line 4 (engine, documented in `docs/effects-library.md`). `inbox --confirm` done for the new clip 3 and the cropped clip 4; the uncropped clip 4 upload and the older uploads are kept in `inbox/`.
- Sparkles stay off. No music in this render.

### Music version (separate PR, not merged)
- `output/kids-pocket-microscope/final/kids-pocket-microscope-music.mp4`, bed `assets/kids-pocket-microscope/music/nastelbom-ukulele-edit.mp3` (the chosen track with the "Hey!" cut out). The no-music file stays the main file. Licence UNVERIFIED, see `docs/kids-pocket-microscope-music-record.md`. Analysis and scans: `output/kids-pocket-microscope/music-bed/`.
- Re-scan of the finished bed with both Whisper models is NOT complete (Groq daily request limit).

### Rights record (concept ad)
- Concept ad, fictional product "TinyLab". Dana and Juno are animated characters, never real customers. The "calm cup of coffee" line is a dramatization.
- UNVERIFIED: price $29.99, free shipping, 30-day returns, all product facts.
- Likeness, voice and footage rights: not checked.
- Sound effects: from the bundled Pixabay set, rights only as stated by the bundled CREDITS.md, not verified.
- Font Fredoka (SIL OFL): `OFL.txt` is MISSING from `assets/kids-pocket-microscope/brand/`. Flagged, not blocking.
- Music: none in the main (no-music) render. The music version uses an edit of `nastelbom-ukulele-454043.mp3`; licence UNVERIFIED (blank record).

## Decisions made
- **Clip 2 "Whoa" cut:** "Whoa," removed from Dana's line (audio, picture, captions). Non-destructive cut of source frames 138-156 (4.600-5.233 s, 0.633 s) in `trim.manual_cuts`, hard video cut, 25 ms audio crossfade, 5% punch-in after the cut (`intro.punch_ins`). Line 2 is now 19 words, an owner-approved exception (`words_exact_by_line`), reason: a cut fix. Total approved words 100. Total length 40.2 s.
- **8 sound cues:** 13.67 clip 3 shing (0.45 s, starts with the sweep, under the voice), 19.37 shimmer, 26.52 clink, 32.93 price pop, 34.19 free-shipping pop, 34.95 30-day pop, 35.99 button click + chime, 37.70 end-hold shing. All 18 dB under the local voice peak.
- **Shine sweeps:** clip 3 (0.2 s into the clip) and end hold (0.5-1.1 s into the hold, follows the 3% push-in). `#FFF6EC`, 40%, 12% width, 20 deg, 0.6 s, ease-in-out, product-only mask (outside pixels unchanged).
- **"so" caption (clip 1):** onset 5.80 s (`word_time_overrides`). "That's" (clip 2) at 10.87 s.
- **Music:** `nastelbom-ukulele-454043.mp3` stays in the repo, unused (vocal-like hits, no clean 40.2 s window). Settings kept under `audio.music_bed_off`.
- **Masking rule (music mix):** voice at least 10 dB above the music in 1-4 kHz in every half-second window; gentle 4 dB dip in 1-4 kHz, duck up to 8 dB while speech is present. Worst case still to be measured on a real track.
- Sparkles off.

## Still open
- New music track: check with 6 s slices every 3 s on both Whisper models; reject only if BOTH hear the same real word in the window; pick a 40.2 s window with no agreed hit. Then build and render `kids-pocket-microscope-music.mp4`.
- Masking windows at 17.0, 17.5, 27.0, 28.5 s (voice almost no 1-4 kHz energy): decide duck up to 14 dB or skip windows where the voice band is under about -45 dB.
- Unverified: $29.99, free shipping, 30-day returns, product facts. "Calm cup of coffee" is a dramatization. Likeness, voice, music and footage rights unchecked; sound-file rights only as stated by the bundled CREDITS.md.
- `OFL.txt` missing from `assets/kids-pocket-microscope/brand/`. Clip 5 caption sits below the y 1440 safe line (owner's choice).

## Commands
```
python3 scripts/build.py kids-pocket-microscope check-clips
python3 scripts/build.py kids-pocket-microscope timing
python3 scripts/build.py kids-pocket-microscope graphics
python3 scripts/build.py kids-pocket-microscope audio        # mix-final.wav; mix-music.wav only with audio.music_bed
python3 scripts/build.py kids-pocket-microscope mux          # check + render + mux -> output/kids-pocket-microscope/final/kids-pocket-microscope.mp4
python3 scripts/build.py kids-pocket-microscope mux --mix mix-music.wav --reuse-silent --final output/kids-pocket-microscope/final/kids-pocket-microscope-music.mp4
python3 scripts/build.py kids-pocket-microscope report
python3 scripts/build.py kids-pocket-microscope safezone
python3 scripts/build.py studio-manifest kids-pocket-microscope
```
Older-project byte check: `/tmp/.../scratchpad/ident` (old = engine at 3e75f0e), `./run.sh new`, compare md5 (normalise the root path in *list.txt and harness-*.html).
