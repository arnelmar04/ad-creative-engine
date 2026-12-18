---
name: make-ad-video
description: Make a vertical video ad end to end with the repo's config-driven system (format and strategy, hooks and scripts, Flow clip prompts, inbox sorting with reference files, one-command build, review, report). Use when the user says /make-ad-video, "recommend" a format and strategy, "make an ad video", "inbox done" or "build <name>".
---

# make-ad-video

One command builds the video once the clips exist. Everything the system does is documented in `docs/ad-video-system.md`; the one entry point is `python3 scripts/build.py <name> [stage]`. Formats and strategies are data: read `style/formats.json` and `style/strategies.json`, never hard-code them here.

## Hard rules (never break, never ask to relax)

- **The user generates every image and video themselves** (Flow, their own tools). Never call any generating MCP tool, never generate or fetch images, video or audio. No ElevenLabs.
- **Never ask for, read, look for or print a key.** Groq runs through the network proxy with no Authorization header.
- **Logos are used exactly as supplied.** Never redraw, recolour, resize in place or convert them.
- **No portfolio link or URL on screen.** **No B-roll** unless the user uploads some and says to use it.
- **No music baked in** (`audio.music` is `"none"`); uploaded music is stored in `assets/<name>/music/` and not mixed.
- **Assembly is `scripts/build.py` only.** Do not hand the edit to any other editor or tool. If the chosen format needs a scene type that does not exist (only drag-drop-file, command-stats, toggles, command-timeline, toolkit, idle-brief, brief-to-ad-reveal, handoff-wait, brief-written, straight-through, send-any and end-card exist), say so and list exactly which scene types are missing and what each would need (inputs, motion, triggers, safe-zone behaviour). Do not build around it silently.
- **Fresh branch off `origin/main` for every task**, then open a PR and merge it (`gh api`, squash). `git fetch origin` first. Do not touch existing finished videos in `output/*/final/`. Never commit `.build/` or inbox files.
- Never guess: if something is unclear, stop and list the options.

## Truth and rights

- **Never invent** product facts, ingredients, results, statistics, reviews, testimonials, awards, guarantees, prices, discounts or certifications. Use only what the user supplied (brief, notes, reference they confirm). Anything not given is `[PLACEHOLDER: ...]`.
- **Mark anything unverified as UNVERIFIED**, in the strategy, the script and the report. A claim from a reference video or link is UNVERIFIED until the user confirms it is theirs to make.
- **Never present an AI character as a real customer.** No fake review, "I used it for 30 days" or customer identity from an AI avatar. Testimonial format needs a real, permitted source (see its steps); if there is none, stop and say so.
- **Rights check** for likeness, voice, music, footage and fonts: ask what the user owns or has licensed, and in the report say which you checked and which you **could not** check (you cannot see licences, releases or font files' terms). Never claim a rights check you did not do.
- Meta policy still applies (`CLAUDE.md`): no personal-attribute language, no health-outcome before/after claims.

## Approval gates

1. **Gate 1: stop after the strategy** (format, strategy, mode, reference conclusions). Wait for approval. No hooks or scripts before it.
2. **Gate 2: stop after the script** (hooks chosen, every line counted). Wait for approval. **No Flow prompt is written before gate 2.**
3. Then the existing stop at (d): the user generates clips and says **inbox done**.

## Start step: what the page sends

The AI Advertising Studio page (or the user) can send: **Format** (id), **Strategy** (id), **Script mode** (lead | partial | full), **Look**, **Reference** (links, files, notes), **Notes**. Plus the usual: product, audience, offer, CTA, must-avoid, and for `partial` or `full` the script they supplied.

- Validate Format and Strategy against `style/formats.json` and `style/strategies.json`. Unknown id: list the valid ones and stop.
- Look: **A** (liquid glass), **B** (smoked glass and champagne), **C** (editorial type) or **D** (Dynamic Island capsules, the default). Save it as `look` in `projects/<name>/project.json`. Any other value: list the four and stop. Specs: `docs/effects-library.md`.
- If **Format or Strategy is missing**, run the **recommend** step, show it, and wait. Do not pick for the user.
- Save the approved choices to `projects/<name>/project.json` (`format`, `strategy`, `mode`, `reference`, `speaking_pace_wps`, `clip_seconds`).

## Recommend (the page's Recommend card, or any time Format or Strategy is missing)

Read the brief, notes and `projects/<name>/reference/notes.md` if it exists. Return exactly:

- **One format** and **one strategy** (ids and names), each with the reasons taken from the brief.
- **What I would not use** and why (the nearest wrong choices).
- **Assumptions** (what I guessed because the brief is silent, marked UNVERIFIED).
- **Runners-up**: one alternative format and one alternative strategy, with when each would win.
- **Build status** of the format from `style/formats.json` (`ready`, `partly-ready`, `needs-build-support`). If not `ready`, list exactly which scene types are missing and what each would need.

Then stop (gate 1). Never recommend a format whose steps need facts the brief does not contain without saying which facts.

## Steps

Name the project in lowercase-with-dashes (`<name>`).

**(a) Intake.** Ask in one message for what is missing from: the product or service, who it is for, the one thing to say, the offer (or none), what must not be said, the CTA, and the rights questions above. Read `CLAUDE.md` and any brief in `briefs/`. Write `briefs/<name>.md` in the shape of `briefs/ai-ad-portfolio.md`. Anything not given is `[PLACEHOLDER: ...]`.

**(a2) Reference.** If the user supplied reference links, notes or files: try to open each link (WebFetch). If you cannot open one, say so plainly and list it for the user; **never guess what a link contains**. Files named `ref-*` come in through the inbox stage (step e); read them as described there. Use `projects/<name>/reference/notes.md` as input to the strategy. If its suggested format or strategy differs from the user's choice, **show both and ask**.

**(a3) Strategy (gate 1).** Present format steps and strategy beats side by side as a beat list the script will follow, the build-status note, `mode`, reference conclusions and every UNVERIFIED item. Stop.

**(b) Hooks and scripts.** Follow the **format steps** and the **strategy beats**; each script line maps to a step or beat. Script rules from `CLAUDE.md` (hook in the first 3 seconds, first person, sound-off captions, one direct-response angle per script; Meta ads 15 to 30 s, a walkthrough longer only if the user says so, then set `duration_range`). Script mode:

- **lead**: write several hooks and two or three full scripts; the user chooses.
- **partial**: keep everything the user supplied exactly; fill only the gaps; end with a list of **what I added**.
- **full**: preserve the supplied script **word for word and never rewrite it**. Do not fix grammar or wording. Flag conflicts (with the format steps, strategy beats, brief, truth rules, Meta policy) and lines that do not fit the clip length, with the word-count advice below, and **wait for the user's decision**.

**Word count and clip length (every time lines are written or checked).** Read `speaking_pace_wps` (default 2.5) and `clip_seconds` (default 8) from project.json. For each line: count words (a `[PLACEHOLDER: ...]` counts as one), seconds = words / speaking_pace_wps, and flag any line outside **80% to 100% of clip_seconds** (16 to 20 words at the defaults). For each flag say how many words to add or cut, or suggest a split into 2 clips. Show a table: line, words, est. seconds, status. `python3 scripts/build.py <name> check-clips` prints the same check for the saved lines.

**(b2) Script (gate 2).** Show the chosen script with the table and the UNVERIFIED list. Put it under `## Script` in the brief as `- 0-7s: <line>`. Stop and wait. Only then continue.

**(c) Flow clip prompts.** Run `python3 scripts/build.py <name> new`, then fill `projects/<name>/project.json` (lines = the approved lines, scenes and trigger words that actually occur in the lines, logos names). Write `prompts/<name>-flow.md`: one copy-paste prompt per line, **every clip**. Each prompt contains the full contents of `style/avatar-locks.md` pasted verbatim (all locks, never shortened; include PRONUNCIATION only when the line names MCP, FFmpeg, HyperFrames or Groq), then the shot description, and **ends with** `He says: "<the exact approved line>"` as its last line. For UGC, honour the creator profile and continuity locks from the format steps.

**(d) STOP.** Tell the user: *"Generate the clips and images yourself, then upload everything to `inbox/<name>/` in one go (any file names: clips, images, logos, your own music; reference material named `ref-<anything>`) and say **inbox done**."* Do nothing else until they reply.

**(e) On "inbox done".** Run `python3 scripts/build.py <name> inbox`. Show the table (original name, new path, matched line). Files whose names start with `ref-` are **reference material**: never matched to a script line, copied to `projects/<name>/reference/` (originals stay until the user confirms) and listed in the table. If it STOPS, show the options exactly and wait; answer with `--assign "<file>=<line>"`, `--ignore "<file>"`, or `--replace <line>` only as the user decides. Then:

- **Read the reference.** Images: look at them. Videos: extract about 8 evenly spaced frames with ffmpeg (`ffprobe` for the duration, then `ffmpeg -ss <t> -i <file> -frames:v 1 <scratch>/f<N>.jpg`, frames kept in scratch, not committed) and look at them. Text files: read them. Write `projects/<name>/reference/notes.md`: what each reference shows, its hook, pacing, style, and which format and strategy it suggests. State plainly that **sound was not heard** and **links were not opened** unless you could open them. Anything you cannot see is UNVERIFIED.
- If reference notes suggest a different format or strategy than the approved one, show both and ask.
- Run `python3 scripts/build.py <name> check-clips`. It prints the word-count table, then for each clip its measured speech length against `clip_seconds` (lines that run long, or leave a long silence), and the measured words per second. **If the measured pace differs from `speaking_pace_wps`, tell the user the measured number so they can update the Flow tab setting.** Originals stay in the inbox until the user confirms; on their yes run `python3 scripts/build.py <name> inbox --confirm`. Report any file skipped for size.

**(f) On "build <name>".** Run `python3 scripts/build.py <name>` (check-clips, timing, graphics, audio, mux, report). The render takes several minutes; run it in the background and wait. Fix problems in `projects/<name>/project.json`, not in the scripts, unless a scene type is missing: then follow the assembly rule above and stop.

**(g) Review checklist** (from the report and the stills in `output/<name>/stills/`; open the stills and look):
- Duration inside `duration_range`; 1080x1920, 30 fps.
- Hook on screen and spoken inside 3 seconds; captions on from frame 0.
- Safe-zone check PASS (box x 64-888, y 300-960; caption pill y 1000-1060).
- Loudness about -14 LUFS, true peak under -1 dBTP; every effect about 21 dB under the voice; no music.
- No overlap with his face or the captions; text 26 px or more and readable; nothing cut off.
- Logos untouched; no URL or portfolio link on screen; no B-roll; no invented claims; nothing UNVERIFIED shown as fact; no AI character presented as a real customer.
- Spoken words equal the approved lines (the timing stage prints any whisper differences).

**(h) Final report.** Give the path of the mp4, duration, LUFS, true peak, the safe-zone result, the word-count and measured-pace results, anything that failed, **what you could not verify** (rights, reference sound, unopened links, UNVERIFIED claims), and the PR link. Then commit, push, open the PR and merge it.
