# Effects library

Reusable motion-graphics vocabulary for the HyperFrames videos in this repo. Everything here is built in code (HTML, CSS, GSAP, FFmpeg, numpy). No downloads, no one else's text, faces, handles or branding. Logos are the supplied files, used unmodified.

## Arsenal, not a checklist

Arsenal, not a checklist: all effects stay in the library, but a video uses only the ones that fit its spoken moments, usually 3 to 5. Never stack effects to show them off.

- One effect on screen at a time. Trigger it on the spoken word it illustrates and let it run 2 to 3 seconds.
- Never cover the speaker's face or the captions.
- Every effect needs a reason in the script. If no spoken moment calls for it, leave it out.

## Look: iPhone app-screen glass

- Frosted translucent panels: white fill about 14 to 18%, backdrop blur about 24 px, 1 px light border, radius about 44, soft shadow.
- White text, Inter Display, one accent (yellow `#FFD27A`). Check boxes and toggles may use iOS green.
- No phone frame, no status bar, no solid cards, no chroma key. Build panels in the same composition as the video (or with real alpha) so the blur sees the real background.
- Keep graphics inside the safe box: x 65 to 888, y 300 to 995. Nothing right of x 888 below y 840.
- Text on glass must keep at least 4.5:1 contrast. Sample the rendered pixels to prove it.
- Logos: supplied files only, unmodified, shown as rounded app icons. Never draw or recolour one.

## Effects

| Name | What it is | Use it when he says |
| --- | --- | --- |
| `glass-widgets` | Rounded glass tiles that pop in one by one, each with an app icon and a one-line job | a set of tools |
| `spotlight` | Everything dims except one glass element that lifts and glows softly | the one thing that matters |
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
| `drag-drop-file` | A cursor drags a file chip or photo into a glass box; rows tick in |
| `slash-menu` | Typing `/` opens a command list |
| `typed-command` | A command is typed, then sent with a press on the send button |
| `tap-cta` | A cursor taps each call-to-action row in turn (no URL on screen) |
| `edited-by-pill` | A small glass pill credits the maker at the edge of the frame |

## Sound design

- Synthesize in code or FFmpeg only. Pitch to A major pentatonic: A, B, C#, E, F#.
- Minimal: about 12 to 16 sounds in a whole video. Tick for a row or chip, pop for a panel entering, small ding for a check, click for a typed command, soft chime for the big moments.
- Mix about 24 dB under the voice, high-passed at 200 Hz. Nothing during an avatar move or glide.

## Music direction

- Uplifting, joyful and encouraging. Never sleepy or lonely. A major only, no minor chords, no dissonance.
- Progression A, D, E, D, repeating, two bars per chord at about 96 BPM. A final A (add9) rings out on the end card.
- Voices: warm pad (soft saw and sine, low-passed near 3 kHz), bright soft plucks in a gentle major arpeggio in eighth notes, soft bass on the chord roots, very quiet shaker on the off-beats.
- Stages: first seconds pad and sparse plucks only; then the full arrangement; the end card gets the final chord with a slight lift and a 2 s fade out. Fade in over 1.5 s.
- No vocals, nothing that thumps, keep 1 to 4 kHz light so the voice stays clear.
- Mix about 22 to 24 dB under the voice, ducked about 6 dB more while he speaks. If a track exists in `assets/<project>/music/`, use that instead at the same level and ducking.
