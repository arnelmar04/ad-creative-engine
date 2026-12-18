# Ad video system

How the AI ad portfolio video (v1 to v3-2, PRs #8 to #17) became one config-driven build. A new video is: write the brief and script, generate the clips yourself, drop everything in `inbox/<name>/`, run one command.

```
python3 scripts/build.py <name> new        # scaffold projects/<name>/, assets/<name>/, inbox/<name>/
python3 scripts/build.py <name> inbox      # sort the uploads (stops and asks if anything is unclear)
python3 scripts/build.py <name>            # check-clips, timing, graphics, audio, mux, report
python3 scripts/build.py <name> mux --final /some/scratch.mp4   # build somewhere else (the proof run used this)
```

Rules that never change: no MCP calls, nothing generated (no AI image, video or audio), no key is read or printed (Groq is reached through the network proxy, no Authorization header), the approved script and clips are never edited, no b-roll unless the owner adds it, no baked music, logos used as supplied, no portfolio link on screen.

## Where things live

| Path | What |
| --- | --- |
| `briefs/<name>.md` | brief and the approved script (`## Script`, one line per spoken line, 16 to 20 words each) |
| `projects/<name>/project.json` | everything the build needs (see Config) |
| `projects/_template/` | blank config and folder skeleton copied by `build.py <name> new` |
| `inbox/<name>/` | where the owner uploads every file, any names |
| `assets/<name>/{clips,voiceover,brand,music,broll,images}/` | sorted files. `clips/line-<N>.mp4` after the inbox |
| `output/<name>/timing/` | `groq/*.json` transcripts, `timing*.json`, `sfx.json`, `levels.json`, `safezone.json` |
| `.build/<name>/` | scratch (gitignored): `base.mp4`, `voice.wav`, `graphics/` (HyperFrames project), `audio/mix-final.wav`, `silent.mp4` |
| `output/<name>/final/` | finished mp4s |
| `style/formats.json`, `style/strategies.json` | the 11 formats and 12 strategies the skill reads (see Studio workflow) |
| `projects/project.schema.json` | schema of `project.json` |
| `projects/<name>/reference/` | `ref-*` files from the inbox and `notes.md` |
| `scripts/build.py`, `scripts/adv/*` | the system (`cfgmod`, `groq`, `clips`, `pace`, `video`, `graphics`, `audio`, `mux`, `report`, `inbox`, `safezone.js`) |

## AI Advertising Studio workflow

The `make-ad-video` skill (`.claude/skills/make-ad-video/SKILL.md`, command `/make-ad-video`) takes the fields the AI Advertising Studio page sends: Format, Strategy, Script mode, Look, Reference, Notes. Formats and strategies are data in `style/formats.json` and `style/strategies.json`; the skill reads them and nothing is hard-coded.

**Formats** (id: build status): talking: ready. explainer, cutdowns: partly ready. ugc, dr, vsl, product, brand, hospitality, testimonial, motion: needs build support. Each format lists its story steps and its best strategies in the JSON.

**Strategies:** pas, bab, aida, hook-story-offer, demo-first, myth, social-proof, curiosity, founder, old-new, objection, offer (beats and best formats in the JSON).

**Recommend.** With Format or Strategy missing, or when the page's Recommend card asks, the skill reads the brief and returns one format, one strategy, reasons, what it would not use, assumptions and runners-up, then waits for approval.

**Script modes.** `lead`: write hooks and scripts. `partial`: keep everything supplied, fill only the gaps, list what was added. `full`: the supplied script is preserved word for word and never rewritten; conflicts and lines that do not fit the clip length are flagged and the owner decides.

**Truth and rights.** Never invent product facts, ingredients, results, statistics, reviews, testimonials, awards, guarantees, prices, discounts or certifications. Only what the owner supplies is used; the rest is `[PLACEHOLDER: ...]` or marked UNVERIFIED. An AI character is never presented as a real customer. Likeness, voice, music, footage and font rights are checked with the owner, and the report says what could not be checked.

**Approval gates.** Stop after the strategy. Stop after the script, before any Flow prompt. Then stop for the clips ("inbox done").

**Assembly is `scripts/build.py` only.** No other editor takes over the edit. If a format needs a scene type that does not exist, the skill lists the missing scene types and what each would need. Only the six types in Scene types exist. For orientation, what the not-ready formats would need (an assessment, not built): UGC and testimonial need a clips-only scene path (full-frame clip, lower-third name card, product-in-hand callout); dr, vsl and product need an offer/price card, a proof or review card (verified text only), a feature callout and a hero-shot reveal; brand needs a title/signature card with sound hold; hospitality needs a property facts card, map/location tag and a booking CTA; motion needs the Question, Move, Number, Deliver scene set and per-word kinetic captions; explainer (partly) and cutdowns need a master-reuse stage with per-platform ratio crops and a naming/versioning step, which `build.py` does not have.

## Word count and clip length

`speaking_pace_wps` (2.5) and `clip_seconds` (8) are in `project.json`. Per line: seconds = words / speaking_pace_wps (`[PLACEHOLDER: ...]` counts as one word); a line is on target at 80% to 100% of `clip_seconds` (16 to 20 words at the defaults). Off-target lines get "add N words", "cut N words" or "split into 2 clips". `check-clips` prints this table, and after the clips are in it compares each clip's measured speech length (from audio energy, as the timing stage does) with `clip_seconds`, flags clips that run long or leave a long silence, and prints the measured words per second when it differs from `speaking_pace_wps` by more than 0.1, so the Flow tab setting can be updated. These are warnings; the approved script is never edited by the build. Optional `speech_max_seconds` in `project.json` (default `clip_seconds`) caps the speech in one clip: a written line whose estimate is over it, and a measured clip whose speech is over it, are flagged. A project may set `speaking_pace_wps` and `clip_seconds` to change the word window (2.6 and 8.04 give 17 to 20 words). Optional `words_exact` makes every spoken line need exactly that many words.

## Reference files

In the inbox stage any file named `ref-*` is reference material: copied to `projects/<name>/reference/` (originals stay until the owner confirms), listed in the table, never matched to a script line. The skill reads them (images directly; about 8 evenly spaced ffmpeg frames per video; text files) and writes `reference/notes.md`: what the reference shows, its hook, pacing, style, and the format and strategy it suggests. It states that sound was not heard and that links were not opened unless they were. `reference.links` are tried; if one cannot be opened it is listed for the owner and never guessed. `notes.md` feeds the strategy step; if its suggestion differs from the chosen format or strategy, both are shown and the owner decides.

## Pipeline, in order, and why

1. **inbox.** Everything the owner uploaded is classified: files named `ref-*` are reference material (copied to `projects/<name>/reference/`, never matched to a line); video by its Groq transcript against the script lines, images by name (logo or not), audio by extension. Confident means ratio 0.85 or better and 0.10 clear of the runner-up. Anything else stops the run and lists options. Files are copied, never moved, and the originals stay until `inbox --confirm`. Files over 100 MB are skipped and reported.
2. **check-clips.** First the word-count table (see Word count), then one clip per line, present, 9:16, with audio, and its transcript matches the line (ratio 0.85 or better), then each clip's measured speech length and pace. The Flow clips are 720x1280 and are scaled to 1080x1920 with lanczos.
3. **timing.** Groq whisper-large-v3 word timestamps (multipart, `timestamp_granularities[]=word`). Whisper word starts are reliable, word ends overshoot, so the speech edges come from ffmpeg `silencedetect=noise=-42dB:d=0.12`. Keep 0.05 s before the first word and 0.10 s after the last, snapped to whole 30 fps frames so the cut never drifts. Approved words are aligned to whisper starts with difflib (a mis-heard word like "cloud" for "Claude" still gets a time). When `timing_lock` is set the fresh result goes to `timing-fresh.json` and the diff is printed; the rest of the build uses the lock, so a released video stays reproducible. Fresh vs lock for the portfolio: 0.6 ms at most, same 1583 frames.
4. **graphics (base video, voice, HyperFrames project).**
   - The base video joins the trimmed clips at exact frame counts (`tpad` before `trim=end_frame`), x264 `-crf 16 -preset medium -g 30`.
   - Glide intro (optional): line 1 is filmed centered, lines 2 to 7 low. For 0.6 s (18 frames, ease-in-out cubic) the centered clip scales to 0.75 and slides until his head sits where it does in the low clips (scale 0.75, tx 105.19, ty 782.25 from hand-measured head positions at 720x1280), then crossfades into the first low frame. The wall is extended from the clip's top row with a 48 px feather. `intro: null` skips it. Option `intro.split_after_word` (used by `brief-to-ad`): the glide happens inside that line, right after the word. The clip is cut at the pause, a frozen frame slides centered to low (no crossfade, silence over the slide), then the rest of the line plays from the same clip held at the low position with the wall extended and blurred along x. Words after the split move later by the glide length; the line stays one clip. Tested on a portfolio clip only (the lengths of the old and new paths match), not on a real brief-to-ad upload.
   - Voice: every clip two-pass `loudnorm` to -14 LUFS, silence over the glide, exact length of the video, 48 kHz stereo.
   - Graphics: one HyperFrames composition per scene plus `cap.html`, built from `scenes` (see Scene types).
5. **audio.** Synthesized sound effects only, mixed on the untouched voice. See Audio.
6. **mux.** `hyperframes check --json`, `hyperframes render`, then `libx264 -preset slow -crf 17 -pix_fmt yuv420p -r 30`, AAC 192k 48 kHz, `+faststart`.
7. **report.** Durations, loudness, SFX-to-voice table, numeric safe-zone check, per-scene stills. Exit code 1 if a hard check fails.

## Look D: Dynamic Island capsules (final)

- Capsules are solid `#05060A`, 1 px border `rgba(255,255,255,.09)`, shadow `0 28px 80px rgba(0,0,0,.55)`, white Inter text. No glass, no blur (the first look, glass, is retired: it needed a backdrop and read as busy).
- Accent amber `#FFB84D`; caption highlight `#FFD27A`; caption pill `#101114`.
- Radius `min(h/2, 84)`. Icon and logo chips are 104 px. Body text is 26 px or more.
- Typical sizes: full-width capsules 824 wide (x 64 to 888), heights 84 to 278; half-width tiles 402 wide. Rows and headers per scene are in `scripts/adv/graphics.py`.
- **Safe box (brief-to-ad): x 64 to 888, y 290 to 1248, one box for captions and graphics** (`safe_zone.includes_captions: true`). Older projects keep their own `safe_zone` (the portfolio: y 300 to 960, captions below it). Nothing right of x 888. Every graphic, including float, entrances, exits, dragged chips and cursors, is measured every 40 ms by `safezone.js` and must stay inside, and children must stay inside their capsule.
- **Captions:** pill at `caption.y` (default y 1000 to 1060, 60 px tall; `caption.overrides` can set another y per line), x 64 to 888, 42 px Inter weight 900, at most 3 words per group, current word in `#FFD27A`. They are on screen from frame 0. His head top is at y about 1146, so the pill never touches his face.
- Logos: the supplied PNGs, byte for byte. Only the chip around a logo moves; the logo image is never animated, drawn or recoloured.

### Motion rules ("alive")

- A pill (132x46 at x 476, y 330) is the origin of every capsule: capsules `grow()` out of it and `shrink()` back in. Overshoot is vertical only (`back.out`); where the headroom to the safe-box edge is under 35 px there is no overshoot.
- Content pops in with scale 0.96 to 1, `back.out(1.6)`. Exit all at D - 0.42 s, 0.36 s long (0.3 / 0.26 for the shortest scene).
- A 3 px float, clamped inward at the box edges. An amber glow pulse on the active item.
- One idea at a time, triggered on the spoken word, never longer than the line. Use x, y and scale transforms (never left/top). Initial hidden states in `gsap.set` outside the timeline; one paused timeline per scene at `window.__timelines[id]`.

### Scene types and effect mapping

Only these eight exist (the last two were added for `brief-to-ad`). A new type needs new code in `graphics.py` (a `scene_<type>`, a `beats_<type>`, an entry in `TYPES`).

| type | looks like | used for |
| --- | --- | --- |
| `drag-drop-file` | a file chip is dragged into a drop capsule, rows tick (Product, Website, Product image, Audience) | "you tell me about your product" (`drag-drop-file`, `todo`) |
| `command-stats` | status header, typed command, `/` menu, three stats (word flip, tick count, number count-up) | "multiple hooks, scripts and a prompt for every shot" (`typewriter`, `slash-menu`) |
| `toggles` | five switches turn on one by one on their spoken words | "pick the strongest ... then generate" (`apple-toggles`) |
| `command-timeline` | typed command, timeline with moving playhead, finished banner, four chips | "paste everything into one folder and type one command" (`typed-command`, `timeline`) |
| `toolkit` | title, MCP pill, four logo tiles on their spoken names | "built on Claude Code, MCP ..." (`glass-widgets`) |
| `end-card` | headline, three tap rows (no URL on screen), cursor tap, closing line | CTA (`tap-cta`) |
| `idle-brief` | document capsule with an idle dot, chips (Editor, Studio, Shoot) on their spoken words, a "Waiting..." capsule | the brief sitting idle (VSL hook and stakes). Optional `end` trigger leaves a gap where the avatar is shown alone |
| `brief-to-ad-reveal` | "Finished ad" header with a tick and a 9:16 tag, plus a 9:16 frame taken from the avatar's own base video (nothing generated) | brief in, finished ad out |
| `straight-through` | three role chips (Editor, Studio, Shoot) in on `chip1..3` and struck out on `strike`; a capsule (`title`, a track, `result`) opens on `main`, the track fills on `go` and ticks on `done`, then a light keeps running along it. Optional `chip_size`, `size`, `track`, `pad`. Default 824 x 304 at x 64, y 310. Looks A, B, D (no Look C) | the old way replaced by one straight line (line 4) |
| `send-any` | three rows (`rows`: label + icon `page`, `doc` or `chat`) open on `row1..3` and tick on `tick1..3`. Optional `size`. Optional `finish` {label, size} with trigger `finish`: the three rows slide into one phone-shaped finished-ad card (picture area and a short bar holding `label`; no logos, no other text). Default 824 x 400 at x 64, y 340 (the card is 394 x 700, centred). Looks A, B, D (no Look C) | the formats the owner accepts (line 5) |
| `handoff-wait` | three chips (Editor, Studio, Shoot) in on `chip1..3`, then a waiting bar ("Each handoff", "more waiting", "going live") fills under them on `bar`. Text keys: `chips`, `handoff`, `more`, `live`. Default 824 x 180 at x 64, y 806 (the free band under the idle-brief and above the captions); limits 660 x 144 to 1080 x 270. Looks A, B, D (no Look C) | the spoken wait between handoffs (line 2, "waiting") |
| `brief-written` | a brief card with a tick (`tick`), "three more handoffs" (`handoffs`) crossed out (`strike`), then "an ad" (`ad`). Text keys: `title`, `handoffs`, `ad`. Default 824 x 450 at x 64, y 340; limits 660 x 360 to 1080 x 675. Looks A, B, D (no Look C) | a finished brief that should not need more handoffs (line 3, "three") |

**Sync audit:** `python3 scripts/sync_audit.py <project>` lists every scene trigger and SFX against its spoken word on the final timeline (on time = 0.15 s before to 0.10 s after). `end-card` takes `triggers` (row1..3, cursor, tap, brief) in place of fixed `beats` seconds, which silently went stale whenever the timeline changed. `pause_cut.glide_pre_frames` / `glide_post_frames` set how much silence stays before and after the glide. Caption grouping no longer drops a word when the last group is a single word.

**Pause cutting** (`trim.pause_cut`, opt-in; v3): `{noise_db -35, min_s 0.35, keep_frames 4, xfade_frames 3, lead_frames 2, tail_frames 3}`. Each clip's leveled audio is scanned with silencedetect at `noise_db`; every silence longer than `min_s` keeps `keep_frames` frames on each side and the two sides cross-dissolve (video xfade, audio acrossfade) over `xfade_frames`, so a cut pause is `2*keep - xfade` frames (about 0.17 s). Clip edges keep `lead_frames` / `tail_frames`. Cuts sit on the 30 fps grid, video and audio together, no zoom or speed change. Word times, captions, scene triggers, SFX and the glide all read the new timeline (`timing.json` lines carry `groups` (kept frame ranges), `cuts`, `silences`). The glide sits inside the cut that holds the pause after `intro.split_after_word`. Needs the split glide. Set `end_hold_seconds` to the wanted end tail minus the 0.1 s tail frames. Without `pause_cut` the old trimming is unchanged.

Options on existing types: `drag-drop-file` with `single_file: true` (one plain file, no rows or photo); `toolkit` with `together: true` or no `pill` (small caption, four logo tiles at once, evenly spaced, no MCP pill). Any scene may carry an `end` trigger (`{line, word, nth, offset}`) to end before the next scene starts. These variants are look D only.

A trigger is `{line, word (null = first word), nth, offset}`: the start time of that spoken word plus an offset in seconds. A scene starts at its trigger and ends where the next one starts.

## Audio (final numbers)

- **No music is baked in.** `audio.music` must be `"none"`. If the owner supplies a track, it stays in `assets/<name>/music/` and is not mixed.
- Effects are numpy-only (nothing downloaded or generated by a model), band-passed to 1 to 4 kHz (99.5% of the energy), because phone speakers drop everything below that. Pitches are A major pentatonic (E6, F#6, A6, B6, C#7); kinds: pop (capsule opens), tick (row, chip), click (typed command), ding (check), chime (big moments). 67 events in the portfolio video, none during the glide.
- **Each effect peaks 21 dB under the voice peak** around it (window -0.35 s to +0.45 s). Voice gain is exactly 0 dB, no limiter, no ducking. Where voice plus effect would pass the 0.86 sample cap (-1.3 dBFS), only the effect dips for a few ms. How it got here: v3 first, then 16 dB (v3-1), then 21 dB (v3-2), each time the video stream copied untouched.
- Mix is dual-mono 16-bit WAV at 48 kHz (a mono file reads 3 LU lower in LUFS meters).
- **Loudness: -14 LUFS integrated (measured -14.2), true peak under -1 dBTP (measured -1.3).**

## Config (`projects/<name>/project.json`)

`name`, `brief`, `format` (ad format id), `strategy` (id), `mode` (`lead` | `partial` | `full`), `reference {links, notes}`, `speaking_pace_wps` (default 2.5), `clip_seconds` (default 8), `video {width, height, fps}` (older configs called this `format`; `build.py` still reads that shape), `lines [{id, text, clip}]`, `trim {lead_keep, tail_keep}`, `intro {type: glide, line, seconds, frames, scale_end, head{...}}` or `null`, `end_hold_seconds`, `look` (`"A"`, `"B"`, `"C"` or `"D"`), `colors`, `inserts` (optional cutaways, see `docs/effects-library.md`), `caption {y, height, size, max_words, font_weight}`, `safe_zone`, `audio {music: "none", sfx_under_voice_db: 21, sfx_band_hz, peak_cap, target_lufs, max_true_peak_db}`, `logos {dir, names}` (a name may carry its own extension, e.g. `hyperframes.jpeg`; a bare name means `.png`; logos are never converted), `scenes [...]`, optional `timing_lock`, `final`, `duration_range`. Keys starting with `_` are notes.

## Length

Meta ads run 15 to 30 s (CLAUDE.md). The portfolio video is about 52.8 s on purpose and sets `duration_range` to 45 to 60; the report enforces whichever range the project declares.

## Proof run: rebuilding ai-ad-portfolio vs v3-2

`build.py ai-ad-portfolio` (written to a scratch path, v3-2 untouched):

| check | v3-2 | rebuild |
| --- | --- | --- |
| base video stream md5 | `b4c8f937...` | identical |
| voice track md5 | `01c816ac...` | identical |
| audio: LUFS / true peak | -14.2 / -1.3 | -14.2 / -1.3 |
| 67 SFX deltas, dips | -21.0 dB | identical |
| frames / size / fps | 1583, 1080x1920, 30 | identical |
| **final video stream md5** | `42b7b6e8...` | **`85764d8d...` (different)** |

The final video is not bit-identical. Frame by frame it is the same picture: PSNR 53.7 dB average, minimum 47.1 dB, 634 of 1583 frames bit-identical, nothing below 45 dB. Likely causes (not isolated): the s3 and s5 composition scripts read their beats in a generalized shape, and Chromium rendering plus x264 are not guaranteed bit-exact between runs. Treat the system as reproducing v3-2 visually and in audio, not byte for byte.

## What is not verified

- Render determinism depends on machine load. On an idle machine the portfolio rebuild matched v3-2 byte for byte (video md5 `42b7b6e8...`, audio md5 `dc07e15f...`, checked again after the inserts and looks A, B, C were added). Two renders of the same unchanged graphics project made while other work was running gave different video md5s (frame PSNR about 56.8 dB average, 49 dB minimum), so run the proof with nothing else active.

- Bit-identical final video (see above).
- The inbox was tested on simulated files made from the portfolio clips (matching, duplicate, missing line, unmatched, unknown type, over 100 MB, confirm), not on a real Flow upload.
- Studio workflow: the skill rules (modes, gates, truth, reference reading) are instructions followed by Claude, not enforced by code. Reference reading was not run on a real upload, and `check-clips` pace logic was run only on the portfolio clips.
- Only the six scene types exist; a new one needs code. Glide head positions are measured by hand. Looks A, B, C and D exist (see `docs/effects-library.md`); D is the default and the only one used in a finished video so far.
- Each Flow prompt ends with `He says: "<the exact approved line>"`; the locks come verbatim from `style/avatar-locks.md`.
- Groq availability depends on the network proxy; the fresh timing was checked against the lock (0.6 ms).

## Caption height per line (`caption.overrides`)

`caption.y` is the caption pill top for the whole video. A project may add `caption.overrides`, a list of `{"line": N, "until": "glide_end", "y": Y}`:
caption groups of script line N that start before the glide ends sit at Y instead. Used by `brief-to-ad` so the hook captions sit in the wall above the centered head (y 500) and drop to `caption.y` once the head is low.
Effects statuses in `docs/effects-library.md` are unchanged (this is a caption option, not an effect).

## Studio layout keys (caption lines, scene offset and scale, face zone, app zones, URL guard)

- `caption.overrides`: `{"line": N, "y": Y}` puts every caption of line N at Y; add `"until": "glide_end"` (or `"until_t": seconds`) to limit it to the groups that start before that time.
- **Free width and height** (`scene_free_resize`): `scenes[].width` and `scenes[].height` (output px) lay the scene out again inside that rectangle; `scenes[].offset {"x","y"}` is the top-left shift from the default rectangle's top-left, as before. Applies to idle-brief, drag-drop-file (both variants), brief-to-ad-reveal, handoff-wait, brief-written, straight-through, send-any, toolkit (pill and together), end-card, command-timeline and command-stats, in looks A, B and D (Look C has its own editorial layouts: default size only). `toggles` keeps its fixed size (min = max = default). What follows the rectangle: capsule widths and heights, chip and row positions, bar lengths and heights, travel distances, radii. What never stretches: text (font sizes step down with min(1, w/w0, h/h0), never below 26 px), circles, icons, logo discs, the reveal frame (it keeps its 288:510 shape and is centred in its region). A missing width or height keeps the default. Each type has `min_w`, `min_h`, `max_w`, `max_h` (manifest `scene_types[].limits`, per scene `limits`): the request is **clamped** to them, never distorted; the maximum is also capped to 1080 x 1920. Minimum and maximum come from fractions of each type's own default rectangle (`MINMAX` in `scripts/adv/graphics.py`; minimums are where text starts to clip or touch a neighbour, 1.5 x the default as the maximum). The manifest and `sfx.json` report, per scene, `requested`, `placed`, `clamped` and `limits`. At the default rectangle every scene renders exactly as before (checked: 33 before/after stills identical, `output/brief-to-ad/stills-free/identity-before-after.png`). The safe-zone check uses the placed rectangle with the same face-zone and safe-box checks (a width past the safe box, or a graphic over a caption, still fails).
- **Preview pack** (`python3 scripts/build.py <project> preview-pack` prints one JSON, about 220 KB; `preview-pack-test` draws each scene from the pack at its default size next to the engine's own still and writes `output/<project>/preview-test/`): per scene type and variant it holds the HTML for looks A, B and D, the resting state the animation leaves, the default rectangle, the limits, sample texts, the CSS, and one JS function `draw` (clamps width and height, fills the texts, draws the frame in a shadow root; no network, no GSAP). The layout is the engine's own code run on symbolic lengths (`class E` in `graphics.py` emits CSS `calc()` of `--X --Y --W --H`), not a copy. Logos and the reveal frame are plain labelled shapes. Fonts: Inter 300 to 700 (loaded by the page). Known limits: elements the animation moves by a fixed pixel amount (dragged chips, cursors, the third stat capsule's last float) keep their default-size resting transform, except the timeline playhead which follows the width; at other sizes text can sit about 1 px from the engine's render (sub-pixel rounding).
- `scenes[].scale` (one number) and optional `scenes[].scale_x` / `scenes[].scale_y` (kept for old configs, used only when `width` and `height` are absent; each defaults to `scale`). Placed rectangle: x = x0 + offset.x, y = y0 + offset.y, w = w0 x s, h = h0 x s, where (x0, y0, w0, h0) is the default rectangle and s = min(scale_x, scale_y): the shape is fitted, never stretched. Older line follows: the scene's resting rectangle (union of its capsules, the `rect` in the studio manifest) is scaled about its top-left corner, then moved by the offset. 1080x1920 px. Optional `scenes[].hides_avatar` overrides the type default (all types: false).
- `safe_zone` {x0, x1, y0, y1, includes_captions}: with `includes_captions: true` there is one box for captions and graphics. brief-to-ad: x 64 to 888, y 290 to 1248 (the bottom app zone starts at y 1248).
- `intro.head` face numbers (source px on the 720x1280 clips; output px = source x 1.5): `centered_top`, `centered_chin`, `centered_face_xc`, `centered_half_width`, `low_top`, `low_chin`, `low_face_xc`, `low_half_width`. `face_margin` (output px, default 0) grows the zone. `scripts/adv/face.py` turns them into a face box per frame (`output/<p>/timing/face.json`): centered before the glide, the glide's own transform while it runs, then low.
- `build.py <p> safezone` (also part of `report`): every graphic over its visible time and every caption pill over its frames against the face zone (scenes with `hides_avatar` true are exempt), caption pills inside the box, graphics against visible caption pills. Exit 1 on any problem. Needs the graphics stage; renders nothing. If the sandbox has no GSAP at the default path, set `GSAP_JS`.
- `app_zones` [{name, x, y, w, h, source}]: drawn in grey on every report still, with the safe box (green) and the face zone (red). Clean copies go to `stills/clean/`.
- `on_screen_allow`: exact strings allowed to pass the URL guard. The graphics stage fails when on-screen text (scene text, caption words) contains `http`, `www.` or a bare domain ending.
- The studio manifest lists `capabilities`, each scene type's default `rect` and `hides_avatar` (from a real graphics run in a scratch folder: `ADV_SCRATCH`), and for a project each scene's `rect`, `placed`, `offset`, `scale`, `hides_avatar`.
