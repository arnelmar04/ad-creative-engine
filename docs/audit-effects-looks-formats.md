# Audit: effects, looks and formats

Date of audit: 2026-12-15, repo at `origin/main` after PR #20. "Implemented" means code that runs in `scripts/build.py graphics`; "described" means the effect exists only in text. Line numbers are in `scripts/adv/graphics.py` unless another file is named.

## 1. The 14 effects in `docs/effects-library.md`

| effect | status | evidence |
| --- | --- | --- |
| `glass-widgets` | Implemented, but as solid capsules, not glass | `scene_toolkit` (`graphics.py:583`) builds the capsule tiles with logos. The glass material was retired (`docs/effects-library.md:13-15`, `docs/ad-video-system.md` Look D: "No glass, no blur"). |
| `spotlight` | **Described only** | No code dims the scene and lifts one capsule. `grep spotlight` finds only the docs (`docs/effects-library.md:28`). `pulse` (`graphics.py:190`) is a glow pulse, not a spotlight. |
| `todo` | Partly: only as ticking rows inside another scene | `tickOn` (`graphics.py:194`) ticks dots; rows tick in `scene_drag_drop_file` (`graphics.py:370`). There is no standalone checklist scene type (`TYPES`, `graphics.py:696`); `docs/ad-video-system.md:94` maps it to `drag-drop-file`. |
| `apple-toggles` | Implemented | `scene_toggles` (`graphics.py:500`), five switches, `beats_toggles`. |
| `match-cut` | Partly: only the portfolio's glide intro | `glide_frames` (`scripts/adv/video.py:114`), one hand-measured move between clip 1 and the rest (`projects/ai-ad-portfolio/project.json:59`). Not a general effect. |
| `timeline` | Implemented | `scene_command_timeline` (`graphics.py:530`): moving playhead and progress bar to 100%. |
| `typewriter` | Implemented | `typeText` (`graphics.py:199`), used at `graphics.py:476` and `graphics.py:563`. |
| `thumbnails` | **Described only** | No code; only `docs/effects-library.md:34`. |
| `text-behind` | **Described only** | No code and no matte step in `scripts/adv/`; `docs/effects-library.md:35`. |
| `news-headline` | **Described only** | No code; `docs/effects-library.md:36`. |
| `drag-drop-file` | Implemented | `scene_drag_drop_file` (`graphics.py:370`). |
| `slash-menu` | Implemented | menu capsule and `grow` / `shrink` in `scene_command_stats` (`graphics.py:443-475`). |
| `typed-command` | Implemented | typed text then send tap in `scene_command_timeline` (`graphics.py:563`) and `scene_command_stats`. |
| `tap-cta` | Implemented | `scene_end_card` (`graphics.py:615`), cursor tap and ripple (`graphics.py:641-650`). Three row icons exist (grid, mail, chat). |

Also in the docs but not in the list of 14: `edited-by-pill` (`docs/effects-library.md:68`) is **described only**.

Result: 9 of 14 run (2 of those only as part of another scene), 4 are described only (spotlight, thumbnails, text-behind, news-headline), and match-cut is a one-off.

## 2. Looks

| look | status | evidence |
| --- | --- | --- |
| D, Dynamic Island capsules | Implemented, the only one | `graphics.py:31` asserts `C["look"] == "D"`; colours in `projects/*/project.json` `colors`; spec in `docs/ad-video-system.md`. |
| A, liquid glass | **Not implemented at audit time, no spec in the repo** (built later in this PR from the owner's spec) | No code. The only repo hit for "liquid glass" is the vendored HyperFrames catalog (`.claude/skills/hyperframes-registry/references/discovery.md:102`), which is a block list, not a Look spec. |
| B, smoked glass and champagne | **Not implemented at audit time, no spec in the repo** (built later in this PR) | No hit for "smoked glass" or "champagne" anywhere. |
| C, editorial type | **Not implemented at audit time, no spec in the repo** (built later in this PR) | No hit for "editorial type". |

The "Studio Look prompts" were not in the repo; the owner pasted the specs for A, B and C and they were built in this PR (see `docs/effects-library.md`).

## 3. Formats in `style/formats.json` and which `build.py` stages work

The stages are `check-clips`, `timing`, `graphics`, `audio`, `mux`, `report`. They all assume the talking-video shape: one speaking clip per script line, 9:16, clip audio used as the voice, captions from the spoken words, look D, no music.

Pipeline facts behind the table: `check-clips` needs speech and a transcript that matches the line (`scripts/adv/clips.py`); `timing` takes word times from the clip speech (`video.py:63`); `base` joins only the line clips and never b-roll (`video.py:155`); `voice` levels the clip audio (`video.py:191`); `audio.py` refuses any music (`audio.py:26`); scene geometry is built for 1080x1920 (`COMMON_JS` pill at 476,330).

| format | build status | stages that work | what still needs to be built (not built in this PR) |
| --- | --- | --- | --- |
| talking | ready | all six (proven by the byte-identical portfolio rebuild) | nothing |
| explainer | partly ready | all six with a presenter clip per line | a `screen-demo` scene (the owner's screen recording in a frame with zoom callouts) for the "interface or process demonstration" step; the new `walkthrough` and `iso-explainer` inserts cover a simplified version only |
| cutdowns | partly ready | `check-clips`, `timing`, `report` read an existing master's lines; nothing re-cuts one | a `cutdown` stage that takes the approved master, swaps a new hook per platform, trims on spoken-word boundaries to 6/15/30 s, crops each ratio (1:1, 4:5, 16:9) with its own safe zone (today the safe box and all scene geometry are 9:16 only), and names and versions each file |
| ugc | needs build support | clip-per-line speech works through the talking pipeline | scenes that are not the talking avatar (voiceover over product footage, b-roll is stored but never joined), a product-in-hand callout, a lower-third, a creator-continuity check beyond the prompt locks in `style/avatar-locks.md`, and a glide/framing for a different creator (head positions are hand-measured for the portfolio avatar) |
| dr | needs build support | speech stages work | an offer/price card (owner-supplied terms only), a verified review/proof card, a feature callout, an objection-and-answer card, and an end card with a configurable button (today three icons: grid, mail, chat) |
| vsl | needs build support | speech stages work for short scripts | long-form support (the checks assume 8 s clips and there is no chaptering), problem/stakes and evidence scenes (screenshots with a source line), an offer-stack scene, a real-deadline scene, use of b-roll |
| product | needs build support | none without speech | a speech-free path: shot-list timing instead of Groq timing, a clip joiner driven by a shot list not by spoken lines, a spec callout scene (facts from the brief), a real-label scene (the owner's packaging image; `photo-promo` covers a single still), a logo end card |
| brand | needs build support | none without speech; also blocked by a rule | a music and sound-design path (`audio.py:26` refuses all music by design, so the owner must decide to relax that rule), a title/signature card, a speech-free timing path |
| hospitality | needs build support | none without speech | a multi-photo gallery scene (only one photo per `photo-promo`), a verified property-facts card, a location/map tag, a booking-CTA end card, joining owner footage without speech, a speech-free timing path |
| testimonial | needs build support | speech stages work for a real recorded customer | a record in `project.json` of the verified source and permission (not in the schema yet), a name/lower-third card carrying that flag, a quote card with source, a reviews wall of verified text; the rule that an AI character is never presented as a customer is enforced only in the skill, not by code |
| motion | needs build support | none as specified | a no-avatar mode (graphics over a plain background; `mux` requires `base.mp4`), the Question / Move / Number / Deliver scene set (`kinetic-text` and `data-story` inserts are cutaways, not a scene sequence), per-word single-word captions (today 3-word groups with the current word highlighted, `captions()`), a speech-free timing path |

"Stages that work" was judged by reading the code, not by running each format end to end. Only `talking` has been run.
