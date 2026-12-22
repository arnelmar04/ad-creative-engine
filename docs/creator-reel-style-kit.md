# creator-reel-sample: Phase 0 style kit

Reusable style kit for a calm scrapbook talking-head reel (1080x1920, 30 fps, 9:16, Instagram Reels). Everything is made in code. Nothing here comes from a reference creator: own fonts (OFL), own shapes, own sounds. Phase 0 only: plain test boxes and placeholders, no avatar footage, no real UI, no logos.

Files: `projects/creator-reel-sample/style.json` (all text, sizes, zones, timings, sound levels), `fonts/` (fonts and their licences), `sounds/` (pop, click, tick), `review/` (test sheet, 6 s test video, report.json). Code: `scripts/creator_reel/` (`render.mjs` + `page.html` renderer, `sounds.py`, `check.py`, `phase0.py`). Rebuild everything in the foreground (about 15 s): `python3 scripts/creator_reel/phase0.py`. No shared engine file was touched; every path in this PR is new, so older projects are byte-identical (`git diff origin/main --stat` lists only added files).

## Reels safe zones (px, canvas 1080x1920)
Top 250, bottom 440, left 60, right 140 (icon column). Safe box x 60 to 940, y 250 to 1480; captions end at y 1480. Content is centred on x = 500, the centre of the safe box. `check.py layout` fails if any element crosses the box (rotated and scaled boxes are measured as drawn), if two elements overlap, if more than 2 counted items show at once (titles, labels, cards; captions and the sticker do not count; the three-card row is the one exception and shows alone), or if any text is under its minimum.

## Elements and config keys
| Element | What it is | Config keys | Size |
| --- | --- | --- | --- |
| Title | bold serif (Playfair Display 800) on ripped white paper, tilted -2 deg, typed letter by letter with a cursor, key word blue | `title.text, key_word, font_size, max_width, tilt_deg, paper, ink, key_color, rip{step,amp,seed}`; timing `test_timeline.title` (`type_start, type_dur, segments, idle`) | 88 px text; paper 630 x 184 px; zone y 262 to 498 |
| Logo sticker | round white sticker at the left edge, pops in; PLACEHOLDER circle marked "LOGO" (real logos come from Arnel, unmodified) | `sticker.diameter, text, tilt_deg`, `zones.sticker`; `test_timeline.sticker` | 180 px circle, 40 px text; centre x 160, y 620 |
| Caption | bold white sans (Montserrat 800), current word bright, the others dim, one fixed box | `caption.font_size, color_current, color_dim, phrases[{words,start,word_dur}]`, `zones.caption` | 72 px text; box 880 x 120 at y 1360 to 1480 |
| Card | phone-frame test card, pops in (scale 0.8 to 1 with a soft overshoot, 0.28 s) | `card.radius, bezel, pop_in{from_scale,dur,overshoot}`, `zones.card_single`; `test_timeline.card_single` | 234 x 400; text 40 px |
| Pop-forward | scale 1.15, soft shadow, thin cyan glow, 5.5 deg 3D tilt (rotateY, perspective 1200) | `card.forward{scale,tilt_deg,tilt_dirs,rise,fall,shadow,glow,glow_px,glow_blur}` | rise 0.2 s, fall 0.15 s |
| Three-card row | three phone cards across the upper half, torn-paper label above each | `zones.row_cards{y,w,h,gap}`, `zones.row_labels`, `label.texts, tilts, font_size`; `test_timeline.row` | cards 232 x 440 at y 394 (x 90 to 910); labels 46 px text, 78 px paper |
| Idle sway | tiny float and tilt so nothing stays still | `idle{rot_deg 0.35, y_px 3, rot_hz, y_hz, ramp}` | |
| Face placeholder | dashed box, never footage | `zones.face` | 380 x 380 at x 310, y 960 |
| STYLE TEST marker | test only, sits in the top margin | `zones.watermark` | 44 px text |

Zones (named set spots): `title` (60,262,880x236), `sticker` (centre 160,620; 180), `card_single` (383,530,234x400), `row_labels` (y 262, 88 high), `row_cards` (y 394), `face` (310,960,380x380), `caption` (60,1360,880x120). Minimum sizes enforced from config: captions 64, titles 84, labels 44, anything 40.

## Measured numbers (phase0 run)
Reference reels R1/R2 were not in the repo inbox, so the approximations were used: title typed in 0.8 s and on screen about 3.5 s (0.0 to 3.5 s with its exit), sticker pops 0.2 s after the title starts typing (0.5 s) and stays 2 s, card pop 0.28 s, caption word advance 0.55 to 0.6 s.
- Smallest text (px): caption 72, title 88, label 46, sticker text 40, card text 40, face placeholder text 40, marker 44. Smallest rest box heights: title 179.9, caption 72, sticker 180, single card 399, row card 438.9, row label 77.9.
- Sounds (48 kHz, designed so the pop peaks at -20 dBFS, about 18 dB under speech at -14 LUFS whose peaks sit near -2 dBFS): pop 180 ms peak -20.0 dBTP, RMS -33.0 dBFS; click 60 ms peak -22.9 dBTP, RMS -41.5; typing tick 45 ms peak -25.9 dBTP, RMS -43.4. Mix of 28 events over 6 s: -35.2 LUFS integrated, -19.6 dBTP. No LUFS is reported for single sounds.
- Longest time any element stays static: 0.57 s (a caption between word changes); 0.17 s with nothing at all moving. Limit 2 s. Idle sway keeps held elements moving (threshold 0.1 px per frame). The face placeholder and STYLE TEST marker are excluded.
- Loop: the first and last frame come from the same state (blank title paper, nothing else). Lossless frames: max difference 0, 0 differing pixels. After the h264 encode of the review mp4: mean 0.007, max 8 levels.

## Loop
`test_timeline.title.segments`: the blank paper is on screen at frame 0, types, leaves at 3.2 s, and pops back blank at 5.72 s. All idle sway is zero at both ends. `check.py loop` compares the two frames.

## Sounds
Made with numpy in `sounds.py` (no samples, no downloads): pop = short falling sine, click = band-passed noise ping, tick = noise tick with a low thump. Levels from `sounds.*.gain_db` in config. Event times come from the same timeline (`events.json`): ticks on title letters and caption words, pops on pop-ins, a click on each pop-forward.

## Fonts
See `docs/creator-reel-fonts.md`.

## Reference-reel numbers (update 2)
Measurement only: only numbers were taken from the reference reels. No image, text, font or footage from them is in the repo; our own fonts and graphics stay. Every number is listed under `reference` in `style.json` next to the value used. This section replaces the older title/sticker/card/row/caption numbers above where they differ.

| Item | Measured | Used in the kit |
|---|---|---|
| Title typing | 0.6 s with cursor | `test_timeline.title.type_start 0.3`, `type_dur 0.6` |
| Title lines | second line is a separate paper strip, already on screen | `title.strips[1]`, `typed false`; strip 1 is blank at frame 0 (loop state) |
| Title on screen | 3.3 s | 0.3 (typing starts) to 3.6 (exit ends) |
| Title exit | hard pop-out, at most 0.1 s, no fade | `out_mode "pop"`, 0.1 s, scale 1 to 0, opacity held at 1 |
| Title position / width | centre at 22% of height, 70% of width | centre y 422 (22.0%), strip width 756 (70.0%), `pad_y 22`, strips overlap 12 px |
| Sticker | pops 0.27 s after title start, 0.15 s ease, on screen 1.8 s, slides out left, about 25% width, partly off the left edge | in at 0.57, pop 0.15 s, out 2.37; diameter 270 (25.0%); exit is a 0.1 s pop (see conflicts) |
| Single card | pop 0.3 s, held 1.3 s, 62-66% width | pop 0.3 s, in 2.5, out 4.1 (fade-out 0.1), width 691 (64%) |
| Row | labels y 27-32%, cards 33-66%, each 28% wide, small gaps, two-line torn labels | labels y 518-626, cards y 656-934, 256 wide, gap 30, two-line labels |
| Captions | 1-3 words, 0.3 s per word, spoken words bright, upcoming dim | `caption.phrases` chunks of 1-3 words, `word_dur 0.3`, size 72 and 120 px box unchanged |

### Where a measured number could not be used literally (margins were NOT changed)
1. **Sticker partly off the left edge and sliding out left**: the left margin is 60 px, so the sticker stays fully inside (x 68 to 338). `sticker.exit "slide_left"` is built but not used, because it would cross the margin for about 5 frames. Used: 0.1 s pop-out.
2. **Sticker 270 px and single card 691 px** cannot share the 880 px safe width, so they are in sequence (sticker leaves at 2.47, card arrives at 2.5), never together.
3. **Single card 64% wide in portrait** would be about 1200 px tall. Used a landscape 691x330 card at y 610-940, above the face placeholder (y 960).
4. **Row cards 28% wide (302 px) and y 33-66%**: three of them (907 px) are wider than the 880 px safe width, and y up to 1267 would overlap the face placeholder (y 960-1340). Used 256x278 cards (13.3% x 14.5%) at y 656-934 so the pop-forward growth still clears the labels and the face box.
5. **Two-line labels at 44 px** need about 108 px but 27-32% is 96 px. Used y 518-626 (27.0% to 32.6%).
6. **"Title total on screen 3.3 s"** is read as typing start to exit end. The blank paper strip is on screen from frame 0 for the loop.
7. Two sizes were tightened so margin checks pass with the idle sway: title strip padding 26 to 22 px, row cards 260 to 256 px wide.

### Counting
The two title strips are one counted item (`unit "title"`); overlap tests are skipped inside one unit only. Captions and the sticker are still not counted as before; the card row is still shown alone.

## Layout fixes (update 3)
- **Row**: phone-shaped portrait cards 280 x 600 px, gap 20, y 656-1256, span x 60-940 (exactly the safe width). Labels unchanged (two-line torn paper, y 518-626). Pop-forward is now a 20 px lift with glow and shadow (no scale, no tilt, no rotation, no pop-in overshoot): with the cards exactly on the margins, any growth or rotation would cross them.
- **Face placeholder**: 380 x 224 at y 636-860. Requested y 290-860, but the title strips fill y 253-592 and the row labels reach y 630, and only cards may overlap the face box, so the top is held at 636. The layout check lets cards overlap the face placeholder and nothing else.
- **Sticker**: centre x 110, diameter 270, so x -25 to 245. It is the only element allowed past the left margin (`sticker.bleed_left`); top, right and bottom margins still apply to it. Exit is `slide_left`, 0.1 s, fully off screen.

## Motion system and "behind you" layout (update 4)
- **Margins:** top 270, left 65 (allowed 60 to 65), right 140, bottom 440; safe box x 65-940, y 270-1480. Content centre x 502.5.
- **Layers (bottom to top):** background video placeholder, graphics (title, sticker, cards, labels), person cutout placeholder (head 280x340 at y 860, body from y 1160 to the bottom), captions. The person may cover cards and stickers only; the check allows exactly those pairs (plus captions on top of the person). Labels, titles and everything else may not overlap the person.
- **Row:** labels y 300-408, portrait cards 278x600, gap 20, y 450-1050 (x 65.5-939.5). While held, the top two thirds of every card (y 450-850) must be clear of the person (check `card_visible_fraction`); only the bottom third goes behind the head.
- **Easing curves** (defined once in `style.json` under `easing`): `out_soft` (cubic out), `in_soft` (cubic in), `in_out` (smoothstep), `overshoot_small` (back out, s 0.9), `linear`.
- **IN / HOLD / OUT** (`motion` and `test_timeline`): title slides up 40 px and fades in over 0.3 s, hard pop-out 0.1 s; sticker pops out from behind the head (overshoot_small, 0.3 s), then slides off the left edge in 0.1 s; single card rises 300 px from behind the person (0.3 s, small overshoot), drifts 2% scale while held, sinks 0.25 s on exit; row cards rise 0.12 s apart, the named card gets a glow and a 20 px lift (no scale, so the outer cards never cross the margin), cards sink 0.08 s apart; labels pop in with the card and hard-pop out in 0.1 s. Scene changes at 2.5 s and 4.15 s: the old graphic's OUT ends on the beat the new graphic's IN starts, with the tick sound.
- **New check `motion`:** every graphic must move at least 8 px (rect change within 6 frames) when it appears and when it disappears. Captions (word-by-word text) are not graphics for this check.
- **Conflicts:** the title centre moved from y 422 (22%) to 434 (22.6%) and its padding from 22 to 18 px so the idle sway stays under the new 270 top margin. The test starts and ends with no graphic on screen (the title now fades in from frame 0), so frame 0 equals the last frame.

### Sticker and logo update
Sticker diameter 370, centre x 295, y 900, so it spans x 110-480, y 715-1085: fully inside the left safe margin (x 65 or more) and never cut by the screen edge. It sits behind the person layer; the head ellipse hides its right 70 px at y 900 (centre x 295 rather than 270 gives exactly 70 px with the current head). The logo (placeholder text now, the real image later) is centred in the visible part of the circle, x 110 to 410, centre x 260, which is 35.1 px left of the circle centre (`sticker.logo_offset_x`, with the formula in `sticker.logo_note`). The margin check lets the sticker pass the left margin only during its slide-out (phase `out`); at rest, in and hold it must stay at x 65 or more.

## Real assets and the 3D logo look (update 5)
- **Files** (saved by Arnel in `projects/creator-reel-sample/assets/`): `logos/logo-github-clean.png`, `logos/logo-claude-clean.png`, `meme/meme-change-one-line.png` (all used unmodified, as data URIs) and the five screen recordings in `recordings/` (kept local, not committed; `processed/` holds the cropped, trimmed, muted results).
- **Mapping:** 4-56-45PM = agent 1 (typing), 4-46-38PM = agent 2 (searching), 4-49-38PM = agent 3 (results), 5-02-50PM = plan file, 5-05-00PM = reel playing (muted).
- **`scripts/creator_reel/prep_media.py`:** crops the top 130 px (recording pill, clock, signal) off every recording and the black bars off reel playing (1170x1820 at y 486); trims agent 1 all (5.37 s), agent 2 3.5-6.7 s (3.2 s), agent 3 all (4.3 s), plan file 5.5-10 s (4.5 s; the first 4 s with the home screen are never used), reel playing 3-4 s (1.03 s); removes audio; scales to 584 px wide.
- **Row cards** now play agents 1, 2, 3 (cover-fit into the 254x576 screen, so about 11% of the width is trimmed). **Meme** replaces the single card, behind the person for 1.4 s (2.5 to 3.9). Plan file and reel playing are processed and shown on `motion-recordings-cropped.png` but have no slot in the 6 s test.
- **Logos (same 360 px box):** 14 px extruded edge (lighter near the face, darker at the back), glossy diagonal shine on the upper half, thin lit rim on the top-left edge, soft glow, contact shadow, tilt GitHub +4, Claude -4. Motion: pop out from behind the head with a small bounce, one shine sweep (0.5 s), slow float (3 degrees, 7 px), sink back behind the head. Positions used: GitHub centre (290, 785), Claude (765, 800); asked: (290, 775) and (815, 735). Claude moved left and down because the right margin is x 940 (its tilted, extruded box reaches x 939) and the title strips reach y 592.

## Update 6: phone cards, meme, Claude logo, exclusivity
- **Phone cards** are the recording itself in its own shape (aspect 0.487): no bezel, no black box, no bars, never cropped or letterboxed. Corners 44 px, thin light edge 6 px (drawn over the outer 6 px), soft shadow. Row cards 278 x 571 (gap 20, y 450-1021); plan file card 370 x 759, centre x 640, top y 285 (full build scene 2; shown only in the preview `motion-plan-card.png`); each card plays its whole clip while on screen and holds the last frame when the clip is shorter. Reel playing is now the window 3.0 to 7.0 s (4.03 s). Its card has no geometry yet (scene 1 of the full build).
- **Meme:** 520 x 520, tilt -3 degrees, centre x 500, y 556 (asked about 535; the tilted card, its 2% drift and the bounce would cross the 270 top margin), rounded 28 px, soft shadow. It rises from behind the head with a small bounce, holds 1.4 s (2.95 to 4.65 incl. the rise) with a 2% drift, then sinks behind the head. 0 px of it is behind the head at rest, so both text lines are fully visible (measured with sample points on both text boxes).
- **Claude logo** centre y 735 as asked; centre x 776 instead of 803: at x 803 the visible right edge reached 955 (966 during the bounce), and the margin is 940. The margin check now measures the visible silhouette of the logo (alpha outline plus the 14 px extrusion). The "C" is checked at rest: 0 covered sample points, distance from the head ellipse at least 1.34 head radii.
- **Exclusive scenes:** the title, the logos and the meme are never on screen at the same time (new check, 0 frames). Because of that and the 1.4 s meme hold, the test is now 7.0 s: title 0-1.5, logos 1.5-2.9, meme 2.95-4.9, row 4.9-6.6.
- **Report-only measurements** are in `review/motion-card-measurements.json` (made by `scripts/creator_reel/measure_cards.py`).
- Raw recordings stay local (`assets/recordings/`, excluded in `.git/info/exclude`) for re-trims.
