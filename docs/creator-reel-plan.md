# Creator Reel plan (projects/<p>/plan.json)

Everything that changes between two reels is in plan.json. What stays the same is the saved look `creator-reel-v1` plus the page template
`scripts/creator_reel/v4/v4_page.html` (kicker and title wording, positions, motion). Run it: `python3 scripts/build.py <p> reel`.
No plan.json = "no plan". A missing input stops the run and lists it. Work files go to `.build/reel/<p>/`; the project folder is not written.

| key | holds |
| --- | --- |
| project, style, preset, output, video, duration_s | names, final file (output/<p>/reel.mp4), 1080x1920 at 30 fps, total seconds (must match the cuts) |
| lines[] | n, clip (file in assets/avatar-clips), lead_cut_frames, end_cut_frames (whole frames trimmed from a cut) |
| cut | lead_s, tail_s, fade_s, sample_rate: trim around the first and last word, edge fades; original audio only |
| cutout | static_mask and the two model files used for the person matte |
| screens{}, screen_glass, keyrows | recording file, start, end, crop box per screen; the screen glass size; the key-rows frame |
| media, logos | logo, meme and word-logo files; where each 3D logo sits |
| scene_timings, captions, caption_splits, moment_word_time | every graphic's time, the caption chunks (copied from the approved cut) |
| sfx | sounds_dir, kinds, events[] (time, kind, label, db) |
| mix | limiter on the final mix only: limit_dbfs, attack_ms, release_ms, max_reduction_db, target_lufs, voice_scan_lufs |
| encode | crf, preset, audio_bitrate, audio_rate |

Stages (`--only STAGE`, `--from STAGE`, `--clean`): check, cut, cutout, graphics, audio, mux, report.
`scene_timings` and `captions` are values; `v4_timeline.py` still derives them from the word times and writes `review/reel-timing-drift.json` (false = plan matches the words).
A rebuild is expected to differ in a few logo frames (the browser render of the 3D logos is not bit-repeatable); the audio is identical.
