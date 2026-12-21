# Effects library

Reusable motion-graphics vocabulary for the HyperFrames videos in this repo. Everything here is built in code (HTML, CSS, GSAP, FFmpeg, numpy). No downloads, no one else's text, faces, handles or branding. Logos are the supplied files, used unmodified.

## Arsenal, not a checklist

Arsenal, not a checklist: all effects stay in the library, but a video uses only the ones that fit its spoken moments, usually 3 to 5. Never stack effects to show them off.

- One effect on screen at a time. Trigger it on the spoken word it illustrates and let it run 2 to 3 seconds.
- Never cover the speaker's face or the captions.
- Every effect needs a reason in the script. If no spoken moment calls for it, leave it out.

## Looks

A video has one look, set with `look` in `project.json`: `A`, `B`, `C` or `D`. D is the default and the only one used in a finished video so far. All four share the same rules: safe box x 64 to 888, y 300 to 960; nothing over his face; the caption pill fixed at y 1000 to 1060; the owner's real logos from `assets/portfolio/logos/`, unmodified; the same alive motion (entrance from a small black pill with a short springy overshoot, exit back into it, floats of 3 px, a soft glow pulse, one bold motion at a time, every pop and tick on a Groq word time with one soft sound effect each); icon chips at least 104 px (A, B), body text at least 26 px (A, B) or 36 px (C). Code: `scripts/adv/looks.py` (A, B skins and C styles) and `scripts/adv/graphics.py` (C layouts). Looks A and B keep D's layouts and restyle them; C has its own layouts for all six scene types. The scene inserts adopt each look's colours and type weight (my adaptation: the look specs cover scenes, not full-screen cutaways).

| look | surface | type | accent | details |
| --- | --- | --- | --- | --- |
| A, liquid glass | frosted translucent panels: white fill about 14 to 18% with a lighter top-left gradient, backdrop blur 60 px, 2 px specular edge with a bright inner top highlight, radius 68, soft shadow | white; a faint text shadow keeps it readable | caption yellow `#FFD27A` | no solid cards, no phone frame, no status bar. The blur sees the real wall because the panels are built in the same composition as the video. |
| B, smoked glass, champagne | dark glass `rgba(6,8,13,.66)`, backdrop blur 40 px, 1 px champagne hairline `#E6C98F` at 45%, radius 56 | light (300) for titles and labels, small caps step labels with wide letter spacing in champagne | champagne `#E6C98F`; the caption yellow stays | one accent only. Toggles and ticks use champagne. |
| C, editorial type | no panels: the boxes are invisible and carry only the motion; a soft dark scrim gradient sits behind the text only | headlines 96 px light (300) with the key word bold, body 36 px or more, small caps labels in yellow, 1 px white hairlines between rows, logos 104 px | caption yellow `#FFD27A` | headlines are 84 px where a title is too long for 96 (toolkit); the key word is the last word, or the highlight word on the end card. |

Look A also covers the `single_file` option of `drag-drop-file` and the `together` / `no_pill` options of `toolkit` (checked in stills over the real brief-to-ad avatar, not yet in a rendered video). On that avatar the head sits at about y 620 to 1000 of 1920, so any glass panel below y 620 covers the face; see the brief-to-ad stills.

Notes and limits: B keeps D's separate row pills, so its rows are hairline-edged glass bars, not one ruled table. In A and B the iOS-green toggles become the look's accent. The `Step n` pill in A is a solid yellow label. Verified in HyperFrames over a dummy test-pattern avatar with the numeric safe-zone check (all three PASS); not yet rendered over the real avatar, and the legibility of white text on glass over the real wall is not tested.

## Look D: Dynamic Island capsules (default)

Full spec and numbers: `docs/ad-video-system.md`. The earlier "iPhone app-screen glass" look is retired.

- Solid capsules `#05060A`, 1 px border `rgba(255,255,255,.09)`, shadow `0 28px 80px rgba(0,0,0,.55)`, white Inter text, radius `min(h/2, 84)`. No blur, no translucency, no phone frame.
- Accent amber `#FFB84D`; caption highlight `#FFD27A`; caption pill `#101114`. Icon and logo chips 104 px. Body text 26 px or more. Check boxes and toggles may use iOS green.
- Safe box x 64 to 888, y 300 to 960. Captions are a fixed pill at y 1000 to 1060 (42 px, weight 900, 3 words max), on from frame 0.
- Capsules grow out of a small pill (132x46 at x 476, y 330) and shrink back into it; vertical-only overshoot; content pops 0.96 to 1; a 3 px float clamped inside the box.
- Logos: supplied files only, unmodified; only the chip around a logo moves.

## Effects

Status is `built`, `partial` or `described` (text only). It comes from `python3 scripts/build.py studio-manifest` (read from the code); update this column after every engine change.

| Name | What it is | Use it when he says | Status |
| --- | --- | --- | --- |
| `glass-widgets` | Rounded capsule tiles that pop in one by one, each with an app icon and a one-line job | a set of tools | built |
| `spotlight` | Everything dims except one capsule that lifts and glows softly | the one thing that matters | described |
| `todo` | Checklist whose boxes tick as each item is spoken, with a ding per check | a list of results | partial |
| `apple-toggles` | iPhone-style switches that turn green one by one | options being chosen or enabled | built |
| `match-cut` | A shape or position carries across a cut so two scenes read as one move | a change of place or step | partial |
| `timeline` | A track with a moving playhead and a progress bar that runs to 100% | something being built or rendered | built |
| `handoff-wait` | Three chips (Editor, Studio, Shoot) come in one by one, then a waiting bar fills under them (scene type, talking format, Looks A, B, D) | waiting on handoffs | partial |
| `brief-written` | A brief card, a tick, then "three more handoffs" is crossed out and "an ad" follows (scene type, talking format, Looks A, B, D) | a finished brief that should not need more handoffs | partial |
| `straight-through` | The three role chips are struck out, then the brief runs straight through one line and a finished ad comes out (scene type, Looks A, B, D) | the old way replaced by one step | partial |
| `send-any` | Three accepted formats (PDF, doc, message) as rows that tick on their spoken words, optionally sliding into a phone-shaped finished-ad card via `finish` (scene type, Looks A, B, D) | any input format works | partial |
| `typewriter` | Text typed letter by letter with a caret | a command or prompt | built |
| `thumbnails` | A row or grid of small preview tiles that slide in | several options or clips | described |
| `text-behind` | Big title sits between the wall and the speaker (needs a matte) | a hero word | described |
| `news-headline` | A bold banner that slides in with a short headline | a result or announcement | described |

## Scene inserts

Seven full-screen cutaways, 2 to 4 s each, built by `scripts/adv/inserts.py` and listed under `inserts` in `project.json` (separate from `scenes`, so a video without `inserts` is built exactly as before). An insert covers the avatar with an opaque background for its window only (fades in and out over about 0.1 s); the voice and the captions carry on, and the captions stay on top. One insert at a time, never overlapping another, starting on a spoken word (`start` is the same trigger as a scene). Anything with meaning is kept inside the safe box (x 64 to 888, y 300 to 960); only the background fills the frame. `safezone.js` checks every insert like a scene. Colours come from `colors` in the project config. Each insert adds a few synthesized effects at the usual 21 dB under the voice.

```json
"inserts": [{"id": "i1", "type": "kinetic-text", "start": {"line": 3, "word": "hooks", "nth": 0, "offset": 0.0}, "seconds": 3.0, "words": ["Hooks", "Scripts", "Every shot"]}]
```

| type | looks like | fields (limits) | use it when he says |
| --- | --- | --- | --- |
| `kinetic-text` | 2 to 8 short words slam in one by one, the last in the accent colour | `words` (2 to 8, 14 characters each) | a rhythm of key words |
| `iso-explainer` | three isometric slabs drop in and stack, each with a number and a label | `steps` (exactly 3, 16 characters each) | a three-part idea |
| `data-story` | a big number counts up, optional bars grow, a source line | `number`, `label` (40), `source` (60, required, shown), `prefix`, `suffix`, `decimals`, `bars` (up to 4, value 0 to 100) | a number the owner supplied |
| `photo-promo` | the owner's photo in a rounded frame with a slow push-in and a title | `image` (file in `assets/<name>/images/`, must exist), `title` (32) | the real product or place |
| `walkthrough` | a card of 3 to 4 steps, a cursor ticks each one | `steps` (3 to 4, 30 characters each), `title` (30, optional) | how something is done |
| `ai-glow` | a glowing orb with rippling rings and a short phrase | `text` (24), `sub` (40, optional) | something AI does |
| `minimal-scene` | one calm sentence on a plain page, an accent bar wipes in | `text` (60, up to 3 lines), `kicker` (24, optional) | one thought that needs room |

Rules: numbers, photos and wording come only from the owner (a `data-story` number is UNVERIFIED until the owner confirms it; the build never invents one). A project that asks for an insert that does not fit (too long, wrong count, missing photo, overlap, outside the video) stops at load with a plain message. Insert 3 s windows that start before 3.0 s are allowed but print a note, because the hook should show the avatar.

Verified: rendered in HyperFrames over a dummy avatar and checked frame by frame (avatar hidden only inside the windows) and with the numeric safe-zone check. Not tested over a real avatar clip with a real photo.

## UI moves

| Name | What it is | Status |
| --- | --- | --- |
| `drag-drop-file` | A cursor drags a file chip or photo into a drop capsule; rows tick in | built |
| `slash-menu` | Typing `/` opens a command list | built |
| `typed-command` | A command is typed, then sent with a press on the send button | built |
| `tap-cta` | A cursor taps each call-to-action row in turn (no URL on screen) | built |
| `edited-by-pill` | A small capsule pill credits the maker at the edge of the frame | described (not one of the 14) |

## Sound design

- Synthesized in numpy only (nothing downloaded or generated). Band-passed to 1 to 4 kHz so phone speakers play it. Pitched to A major pentatonic: E6, F#6, A6, B6, C#7.
- Pop for a capsule opening, tick for a row or chip, click for a typed command, ding for a check, chime for the big moments. About 67 events in the 52 s portfolio video; nothing during the glide.
- **Each effect peaks 21 dB under the voice peak around it.** Voice gain 0 dB, no limiter. Final loudness -14 LUFS, true peak under -1 dBTP.

## Music

**No music is baked into the video.** The owner adds music in their own editor. If a track is uploaded it is stored in `assets/<project>/music/` and left alone. (The old music direction, an A-D-E-D progression at 96 BPM, was dropped in v3.)

## Direct-response additions (kids-pocket-microscope)

| Name | What it is | Status |
| --- | --- | --- |
| `price-card` scene | One dark card (price, then two short lines), each shown at its spoken word, no sound effects; `until_end` keeps it to the last frame | built (stills checked, not yet rendered) |
| `text-overlay` scene | One small line of text in a dark pill; `start: {"at": "end_hold"}` shows it only during the end hold | built (stills checked, not yet rendered) |
| `caption.style: "outline"` | White bold text with a dark outline, no pill; `caption.highlight` sets the active-word colour | built (stills checked, not yet rendered) |
| `crop` (per line) | `{"<line>": {zoom, anchor_x, anchor_y}}` crops the 720x1280 source before the 1080x1920 scale | built (stills checked, not yet rendered) |
| `audio.limiter` | Plain gain to target LUFS plus a limiter at `ceiling_db`; prints per-clip gain reduction and flags a worst case over `max_gr_db` | built (measured, not yet heard) |
| `audio.line_compress` | Optional per-line compressor, `{"<line id>": "<ffmpeg filter>"}`, applied before the gain and the limiter so a quiet line can reach equal loudness within the limiter stop limit. Absent key = unchanged behaviour (byte check on 5 older projects: identical). Used on line 4 of kids-pocket-microscope (2:1, threshold -18 dB) | built (measured, rendered, not yet heard) |

## Kid-friendly look additions (kids-pocket-microscope)

| Name | What it is | Status |
| --- | --- | --- |
| `font` (project) | `{"file", "family"}`: a font file from `assets/<project>/brand/` used for all on-screen text; stops with a clear message if the file is missing | built (tested with a stand-in font, not with Fredoka) |
| `caption.pop` | Each caption word pops (scale 1 to 1.1 and back in 0.2 s) when spoken; `reveal` shows a word only when it is spoken | built (stills checked) |
| `caption.outline_color / outline_px / shadow` | Outline colour, thickness and soft shadow of the outline caption style | built (stills checked) |
| `price-card` `toybox` | Off-white rounded card, soft shadow, coral price with a dark outline, one yellow swallow-tail ribbon holding both lines | built (stills checked) |
| `sparkles` scene | Two or three tiny four-point stars, gentle twinkle, fade out; `"off": true` keeps a scene in the config but out of the build | built (stills checked, off until approved) |
| `audio.cues` | Cues built from library sound files: part list with offset, start, dur, fades, gain; onset-aligned; level set by `sfx_under_voice_db` | built (measured) |

| `font.faces` | A font as several weight files (`faces: [{file, weight}]`) | built (Fredoka renders in captions, price card, ribbon and overlay, checked in stills) |
| `end_card` (project) | End hold: slow ease-in-out push-in about a fixed anchor, plus a soft warm glow added only outside a product mask (zero inside it, measured) | built (stills checked, not yet rendered) |

## Jump cut and punch-in (kids-pocket-microscope)

| Name | What it is | Status |
| --- | --- | --- |
| `intro.glide: false` | Turns the intro glide off: no shrunken inset, the line stays full frame (the `head` numbers still feed the face zone) | built (stills and render checked) |
| `trim.pause_cut.hard` | Every pause cut is a hard jump cut (0 cross-dissolve frames, video and audio) | built (stills and render checked) |
| `trim.pause_cut.keep_pair` | `[before, after]` frames kept on each side of a pause cut (5 + 6 = 11 frames, 0.367 s of pause left) | built (stills and render checked) |
| `intro.punch_in` | `{line, percent, anchor [x, y]}`: every segment after the first cut is scaled up and cropped back to 1080x1920 so the anchor pixel does not move; the face zone follows it | built (stills and render checked) |
| `trim.manual_cuts` | `[{line, start_frame, end_frame, audio_xfade_ms}]`: removes a frame range from one line (hard video cut, ~25 ms audio crossfade); the uploaded clip is untouched | built (strip and audio checked) |
| `lines[].cut_words` | Words removed by a manual cut, so the word check ignores them | built |
| `words_exact_by_line` | `{line: n}` owner-approved word count for one line (e.g. 19) | built |
| `word_time_overrides` | `[{line, index, word, t}]` caption onset of one word set on the output timeline | built |
| `intro.punch_ins` | List form of `punch_in` for further lines (clip 2: 5 percent after the cut) | built (strip checked) |
| `shine` | Soft diagonal band (`#FFF6EC`, 40 percent, 12 percent of product width, 20 deg, 0.6 s, ease-in-out) over a product-only mask; changes 0 pixels outside the mask; end-hold sweep follows the push-in (`scripts/adv/shine.py`) | built (stills checked) |
| `audio.music_bed` | Second mix `mix-music.wav`: trimmed music, fades, duck ~4 dB under speech and cues, loudness trim; the no-music mix is untouched. `mux --mix mix-music.wav --final PATH`. Optional keys (defaults keep the old behaviour): `masking_min_speech_frac` (default 0.8), `weak_band_db` + `weak_band_whole_db` (windows where the voice has almost no 1-4 kHz energy must sit that many dB above the whole music), `speech_duck_max_db`, `cue_duck_db`. Fixed a tail-length crash when the mix length is not a multiple of 10 ms | built (rendered and measured for kids-pocket-microscope; not yet heard) |
