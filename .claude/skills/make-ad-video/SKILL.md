---
name: make-ad-video
description: Make a vertical UGC-style video ad end to end with the repo's config-driven system (brief, hooks and scripts, Flow clip prompts, inbox sorting, one-command build, review, report). Use when the user says /make-ad-video, "make an ad video", "inbox done" or "build <name>".
---

# make-ad-video

One command builds the video once the clips exist. Everything the system does is documented in `docs/ad-video-system.md`; the one entry point is `python3 scripts/build.py <name> [stage]`.

## Hard rules (never break, never ask to relax)

- **The user generates every image and video themselves** (Flow, their own tools). Never call any generating MCP tool, never generate or fetch images, video or audio. No ElevenLabs.
- **Never ask for, read, look for or print a key.** Groq runs through the network proxy with no Authorization header.
- **Logos are used exactly as supplied.** Never redraw, recolour, resize in place or convert them.
- **No portfolio link or URL on screen.**
- **No B-roll** unless the user uploads some and says to use it.
- **No music baked in** (`audio.music` is `"none"`); uploaded music is stored and left for the user's editor.
- The approved script and the user's clips are never edited. Unconfirmed numbers, stats and offers stay `[PLACEHOLDER: ...]`; never invent claims.
- **Fresh branch off `origin/main` for every task**, then open a PR and merge it (`gh api`, squash). `git fetch origin` first. Do not touch existing finished videos in `output/*/final/`. Never commit `.build/` or inbox files.
- Never guess: if something is unclear, stop and list the options.

## Steps

Name the project in lowercase-with-dashes (`<name>`).

**(a) Intake.** Ask in one message for what is missing from: the product or service, who it is for, the one thing to say, the offer (or none), what must not be said, and the CTA. Read `CLAUDE.md` and any brief in `briefs/`. Write `briefs/<name>.md` in the shape of `briefs/ai-ad-portfolio.md` (Client, Product, Objective, Target customer, Offer, Key message, Tone, Format, Script placeholder, Mandatory, Must avoid, Proof points). Anything not given is `[PLACEHOLDER: ...]`.

**(b) Hooks and scripts.** Write several hooks and two or three full scripts. **Every spoken line is 16 to 20 words** (count them). Script rules from `CLAUDE.md`: hook in the first 3 seconds, first person, sound-off captions, one direct-response angle per script. For Meta ads keep the total 15 to 30 s; a walkthrough may run longer only if the user says so (then set `duration_range`). Show the options and **let the user choose**. Put the chosen script under `## Script` in the brief as `- 0-7s: <line>`.

**(c) Flow clip prompts.** Run `python3 scripts/build.py <name> new`, then fill `projects/<name>/project.json` (lines = the approved lines, scenes and trigger words that actually occur in the lines, logos names). Write `prompts/<name>-flow.md`: one copy-paste prompt per line. Each prompt is built from `style/avatar-locks.md` pasted verbatim in this order: masculine lock, reference lock, focus lock, eye pattern, studio-mic quality; then the shot description; and it **ends with the exact approved spoken line, verbatim**, on its own last line as `He says: "<line>"`. If `style/avatar-locks.md` still says STARTER WORDING, tell the user their own wording can replace it.

**(d) STOP.** Tell the user: *"Generate the clips and images yourself, then upload everything to `inbox/<name>/` in one go (any file names: clips, images, logos, your own music) and say **inbox done**."* Do nothing else until they reply.

**(e) On "inbox done".** Run `python3 scripts/build.py <name> inbox`. Show the table (original name, new path, matched line). If it STOPS, show the options exactly and wait; answer with `--assign "<file>=<line>"`, `--ignore "<file>"`, or `--replace <line>` only as the user decides. Then run `python3 scripts/build.py <name> check-clips`. Originals stay in the inbox until the user confirms; on their yes run `python3 scripts/build.py <name> inbox --confirm`. Report any file skipped for size.

**(f) On "build <name>".** Run `python3 scripts/build.py <name>` (check-clips, timing, graphics, audio, mux, report). The render takes several minutes; run it in the background and wait. Fix problems in `projects/<name>/project.json`, not in the scripts, unless a scene type is missing (only drag-drop-file, command-stats, toggles, command-timeline, toolkit and end-card exist).

**(g) Review checklist** (from the report and the stills in `output/<name>/stills/`; open the stills and look):
- Duration inside `duration_range`; 1080x1920, 30 fps.
- Hook on screen and spoken inside 3 seconds; captions on from frame 0.
- Safe-zone check PASS (box x 64-888, y 300-960; caption pill y 1000-1060).
- Loudness about -14 LUFS, true peak under -1 dBTP; every effect about 21 dB under the voice; no music.
- No overlap with his face or the captions; text 26 px or more and readable; nothing cut off.
- Logos untouched; no URL or portfolio link on screen; no B-roll; no invented claims.
- Spoken words equal the approved lines (the timing stage prints any whisper differences).

**(h) Final report.** Give the path of the mp4, duration, LUFS, true peak, the safe-zone result, anything that failed or that you could not verify, and the PR link. Then commit, push, open the PR and merge it.
