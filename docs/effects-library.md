# Effects library

Reusable motion-graphics vocabulary for the HyperFrames videos in this repo. Everything here is built in code (HTML, CSS, GSAP, FFmpeg, numpy). No downloads, no one else's text, faces, handles or branding. Logos are the supplied files, used unmodified.

## Arsenal, not a checklist

Arsenal, not a checklist: all effects stay in the library, but a video uses only the ones that fit its spoken moments, usually 3 to 5. Never stack effects to show them off.

- One effect on screen at a time. Trigger it on the spoken word it illustrates and let it run 2 to 3 seconds.
- Never cover the speaker's face or the captions.
- Every effect needs a reason in the script. If no spoken moment calls for it, leave it out.

## Look D: Dynamic Island capsules (current)

Full spec and numbers: `docs/ad-video-system.md`. The earlier "iPhone app-screen glass" look is retired.

- Solid capsules `#05060A`, 1 px border `rgba(255,255,255,.09)`, shadow `0 28px 80px rgba(0,0,0,.55)`, white Inter text, radius `min(h/2, 84)`. No blur, no translucency, no phone frame.
- Accent amber `#FFB84D`; caption highlight `#FFD27A`; caption pill `#101114`. Icon and logo chips 104 px. Body text 26 px or more. Check boxes and toggles may use iOS green.
- Safe box x 64 to 888, y 300 to 960. Captions are a fixed pill at y 1000 to 1060 (42 px, weight 900, 3 words max), on from frame 0.
- Capsules grow out of a small pill (132x46 at x 476, y 330) and shrink back into it; vertical-only overshoot; content pops 0.96 to 1; a 3 px float clamped inside the box.
- Logos: supplied files only, unmodified; only the chip around a logo moves.

## Effects

| Name | What it is | Use it when he says |
| --- | --- | --- |
| `glass-widgets` | Rounded capsule tiles that pop in one by one, each with an app icon and a one-line job | a set of tools |
| `spotlight` | Everything dims except one capsule that lifts and glows softly | the one thing that matters |
| `todo` | Checklist whose boxes tick as each item is spoken, with a ding per check | a list of results |
| `apple-toggles` | iPhone-style switches that turn green one by one | options being chosen or enabled |
| `match-cut` | A shape or position carries across a cut so two scenes read as one move | a change of place or step |
| `timeline` | A track with a moving playhead and a progress bar that runs to 100% | something being built or rendered |
| `typewriter` | Text typed letter by letter with a caret | a command or prompt |
| `thumbnails` | A row or grid of small preview tiles that slide in | several options or clips |
| `text-behind` | Big title sits between the wall and the speaker (needs a matte) | a hero word |
| `news-headline` | A bold banner that slides in with a short headline | a result or announcement |

## UI moves

| Name | What it is |
| --- | --- |
| `drag-drop-file` | A cursor drags a file chip or photo into a drop capsule; rows tick in |
| `slash-menu` | Typing `/` opens a command list |
| `typed-command` | A command is typed, then sent with a press on the send button |
| `tap-cta` | A cursor taps each call-to-action row in turn (no URL on screen) |
| `edited-by-pill` | A small capsule pill credits the maker at the edge of the frame |

## Sound design

- Synthesized in numpy only (nothing downloaded or generated). Band-passed to 1 to 4 kHz so phone speakers play it. Pitched to A major pentatonic: E6, F#6, A6, B6, C#7.
- Pop for a capsule opening, tick for a row or chip, click for a typed command, ding for a check, chime for the big moments. About 67 events in the 52 s portfolio video; nothing during the glide.
- **Each effect peaks 21 dB under the voice peak around it.** Voice gain 0 dB, no limiter. Final loudness -14 LUFS, true peak under -1 dBTP.

## Music

**No music is baked into the video.** The owner adds music in their own editor. If a track is uploaded it is stored in `assets/<project>/music/` and left alone. (The old music direction, an A-D-E-D progression at 96 BPM, was dropped in v3.)
