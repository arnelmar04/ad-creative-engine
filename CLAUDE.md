# CLAUDE.md

Guidance for Claude when working in this repository.

## Project overview

This project generates **Meta (Facebook / Instagram) video ad creatives** for **DTC e-commerce brands spending $500K+/month** on paid social. At that spend level, creative is the main performance lever: every concept should be built to test, scale, and fight creative fatigue.

Typical flow: a brand brief goes in `briefs/` → concepts and scripts are written to `scripts/` → final deliverables (shot lists, variations, exports, test matrices) go in `output/`.

## Creative rules (non-negotiable)

1. **Hook in under 3 seconds.** The first 0–3s must stop the scroll. Lead with the most striking visual, claim, question, or pattern interrupt. No logos, slow intros, or brand throat-clearing up front.
2. **Scripts run 15–30 seconds.** Write to time. Mark timestamps per beat and keep total runtime inside this window.
3. **UGC-style tone.** Sound like a real customer talking to a phone camera: first person, conversational, casual, specific. No polished corporate voice, jargon, or ad-speak.
4. **Every concept uses a direct-response angle.** Tag each concept with exactly one primary angle:
   - **Pain point** – call out a specific frustration, then show the product solving it.
   - **Social proof** – reviews, testimonials, ratings, "X people switched", creator reactions.
   - **Offer** – discount, bundle, free shipping, guarantee, urgency/scarcity.
   - **Before/after** – visible transformation or result.
   - **Us vs. them** – direct comparison to the old way or a competitor category.
   - **Curiosity / pattern interrupt** – an odd, specific, or unexpected statement that makes people stop and wonder. *(Hooks only for now; `generate.py` writes 5 scripts, one per original angle.)*
   - **Mistake / myth** – "I was doing X wrong" or busting a belief (e.g. "I was applying vitamin C wrong"). Don't present a myth as fact unless the brief supports it.

### Hook rules

Apply to every hook (spoken line and on-screen caption). `scripts/generate.py` enforces these and fails the build on a violation:

1. **4 hooks per angle, 7 angles.**
2. **No two hooks in the same angle may start with the same first two words.**
3. **10 spoken words or fewer** (must land inside 3 seconds; a `[PLACEHOLDER: ...]` counts as one word).
4. **Sound like a real customer talking to a friend**, first person, casual. No brand voice (introducing, discover, unlock, "our", "we", "shop now").
5. **No generic hooks.** Every hook must name a problem, a number, or a surprise. Banned: "Okay, I finally tried X", "honest take", "game changer", "obsessed", and similar.
6. **Compliance flags.** Hooks with stats, before/after, competitor comparisons, or product-performance claims get listed in an HTML comment at the top of `hooks.md` for review before they run.

## Script format

Each script should include:

- **Concept name** and **angle** (one of the five above)
- **Target persona** and **awareness level**
- **Hook** (0–3s) – plus 2–3 alternate hooks for testing
- **Body** with timestamped beats (on-screen visual, voiceover/dialogue, on-screen text)
- **CTA** – clear, single action (e.g. "Tap Shop Now", "Get 20% off today")
- **Runtime** – total seconds (must be 15–30)

Write for **sound-off viewing**: key messages must also appear as on-screen captions/text. Default to **9:16 vertical** for Reels/Stories unless the brief says otherwise.

## Working conventions

- Always read the relevant brief in `briefs/` before writing concepts.
- Don't invent claims, stats, reviews, or offers that aren't in the brief; flag them as `[PLACEHOLDER]` for the brand to confirm.
- Stay within Meta advertising policies (no before/after claims implying health outcomes that violate policy, no personal-attribute targeting language like "Are you overweight?").
- Prefer producing multiple variations per concept (hooks, angles, CTAs) so the media buyer can test at scale.

## Tools available for video editing

Cloud sessions are set up for automated video work. A `SessionStart` hook (`.claude/settings.json`) runs `scripts/install_pkgs.sh`, which installs **ffmpeg** (and ffprobe) via apt if missing. It only runs when `CLAUDE_CODE_REMOTE=true`.

- **ffmpeg / ffprobe** – trim, concat, resize/crop to 9:16, burn captions, mix audio, transcode. Verify with `ffmpeg -version`.
- **HyperFrames skills** (from `heygen-com/hyperframes`, vendored in `.claude/skills/`, Apache-2.0, license in `.claude/skills/HYPERFRAMES-LICENSE`) – render HTML + GSAP animation to deterministic MP4. Use `/hyperframes` first; others: `/hyperframes-cli`, `/hyperframes-registry` (captions, transitions, overlays), `/media-use`, `/style-sampling`, `/slideshow`, `/figma`, `/reverse-any-video`, `/remotion-to-hyperframes`.
  - Run the CLI through the skill launcher, not bare `npx`: `node .claude/skills/hyperframes/scripts/plugin-cli.mjs <command>` (e.g. `check --json`, `render . -o out.mp4`). It fetches the published CLI via npm on first use.
  - Rendering needs Chrome (present in cloud sessions) and ffmpeg.
  - The HyperFrames skills send a usage note to HyperFrames (`events`) once per skill start; tell the user first and skip it if they say no.
- **Example**: `output/test/glow-serum-test.mp4` (5s, 1080x1920, animated caption) with its source in `output/test/project/`. Copy that project as a template for new vertical ads.

Video conventions: default 1080x1920 (9:16), 30 fps, captions on screen at frame 0 so the hook lands in the first 3 seconds, keep captions inside the platform safe zones, and put key text at AA contrast or better. Run `check --json` before every render.

## Workflow

- **When a task is done, always open a pull request and merge it into `main`.** Work on the session's development branch, push it, open the PR, then merge it (use `gh api`; `gh pr` is unavailable in cloud sessions). Don't leave finished work sitting on a branch.

## Groq (transcription / LLM)

- Groq access is already connected: the network proxy attaches the API key to every request to `api.groq.com`. Use raw HTTPS (curl or Python `requests`) with **no** `Authorization` header and no `GROQ_API_KEY`. **Never ask the user for a key**, and don't go looking for one.
- Base URL: `https://api.groq.com/openai/v1/` (OpenAI-compatible). List models with `GET /models`.
- Speech-to-text models: `whisper-large-v3` (most accurate) and `whisper-large-v3-turbo` (faster). Word timings: `POST /audio/transcriptions` as multipart with `model=whisper-large-v3`, `response_format=verbose_json`, `timestamp_granularities[]=word`. Send untrusted values with `--form-string`.

## ElevenLabs MCP: hard rules

- **NEVER generate images or videos with the ElevenLabs MCP.** Those are made by the user manually in the ElevenLabs app.
- **Audio only:** you may generate speech/voiceover and transcribe audio through the MCP.
- **Before every audio generation, show the user the exact text and voice, and wait for their yes.** Never retry a generation call, since each call spends credits.
- **Save audio to `assets/<project>/voiceover/`.**
- **Never ask for, read, or store an API key.**

## Asset folders

Per-project raw assets live in `assets/<project>/`, with a `.gitkeep` in each folder:

- `clips/` – generated/filmed shots, named by shot number as `<script>.<shot>.mp4` (e.g. `3.1.mp4` = script 3, shot 1; matches `shotlist.md`)
- `voiceover/` – voiceover audio, one file per script (e.g. `3.mp3`)
- `brand/` – logo, the real product label/packaging image, fonts, colors
- `music/` – background tracks

Final videos go to `output/<project>/final/` (e.g. `script-3.mp4`). To start a new project, create the same four folders under `assets/<new-project>/` (see `assets/glow-serum/`).

## Assemble command

When the user says **"assemble script N for <project>"**:

1. Read `assets/<project>/` (clips, voiceover, brand, music) and `output/<project>/scripts.md` for script N. Report anything missing before building.
2. Transcribe script N's voiceover with Groq whisper (word-level timestamps, see above).
3. Build word-by-word captions with HyperFrames (captions on screen from frame 0, inside safe zones, AA contrast).
4. Cut and join the clips `N.*.mp4` in shot order with ffmpeg to the voiceover timing (1080x1920, 30 fps), mixing in music quietly under the voice.
5. Add the real label from `brand/` (never a generated or invented label) and an end card with the CTA.
6. Run `check --json`, render, and save `output/<project>/final/script-N.mp4`. Verify duration is 15-30s.

## Generating creative packs

- `python3 scripts/generate.py` reads every brief in `briefs/` (or the briefs you pass) and writes `output/<brief-name>/` with `hooks.md` (28 hooks, 4 per angle across 7 angles, with a compliance-review comment), `scripts.md` (5 timestamped 30s UGC scripts), and `shotlist.md` (shot-by-shot, with a Kling/Veo prompt per shot). It enforces the creative rules above and fails if a script breaks them.
- Briefs follow the structure of `briefs/glow-serum.md`. Unconfirmed numbers stay as `[PLACEHOLDER: ...]` and carry through into the output.

For motion graphics and cards, follow docs/effects-library.md

## Making a video ad (reusable system)

Use the `/make-ad-video` skill (`.claude/skills/make-ad-video/SKILL.md`). It runs intake, a recommended format and strategy, hooks and scripts, Flow clip prompts, then the one-command build `python3 scripts/build.py <project> [new|inbox|check-clips|timing|graphics|audio|mux|report]`. Upload clips, images, logos and music to `inbox/<project>/` and say "inbox done". Config lives in `projects/<project>/project.json`. Full spec, decisions and final numbers: `docs/ad-video-system.md`. Avatar prompt wording: `style/avatar-locks.md`.

AI Advertising Studio rules (full detail in `docs/ad-video-system.md`):

- **Formats and strategies are data** in `style/formats.json` (talking, ugc, dr, vsl, product, brand, explainer, hospitality, testimonial, cutdowns, motion) and `style/strategies.json` (pas, bab, aida, hook-story-offer, demo-first, myth, social-proof, curiosity, founder, old-new, objection, offer). Scripts follow the format steps and strategy beats. If either is missing, recommend one of each from the brief and wait for approval.
- **Script modes:** `lead` writes hooks and scripts; `partial` keeps what was supplied and fills gaps (listing additions); `full` keeps the supplied script word for word, never rewrites it, flags conflicts and wrong-length lines, and waits.
- **Truth rules:** never invent product facts, ingredients, results, stats, reviews, testimonials, awards, guarantees, prices, discounts or certifications. Mark anything unverified as UNVERIFIED. Never present an AI character as a real customer. Say which likeness, voice, music, footage and font rights could not be checked.
- **Approval gates:** stop after the strategy; stop after the script, before any Flow prompt.
- **Word count:** per line, seconds = words / `speaking_pace_wps` (2.5); on target at 80% to 100% of `clip_seconds` (8), so 16 to 20 words. `build.py <name> check-clips` checks the written lines and the measured clips.
- **Reference flow:** inbox files named `ref-*` go to `projects/<name>/reference/`, are never matched to script lines, and are summarised in `reference/notes.md` (sound not heard and links not opened unless they were). Never guess what a link contains.
- **Assembly is `scripts/build.py` only.** No other editor takes over the edit. If a format needs a scene type that does not exist, list exactly which are missing and what each needs.

## Studio rules (permanent)

- **Never build scenes, graphics, code or video for a project before the owner sends the build prompt (step 6).** That covers new scene types, scene or graphics changes, engine code, renders and stills for that project.
- **Two gates, always.** Stop at Gate 1 (format, strategy, beats) and wait. Stop at Gate 2 (hooks and script) and wait. Scaffolding with `python3 scripts/build.py <project> new` after Gate 2 is fine; so are the project config and the Flow prompts.
- **After any engine change** (`scripts/adv/`, `scripts/build.py`, `style/`): update the statuses in `docs/effects-library.md`, then print the studio manifest with `python3 scripts/build.py studio-manifest [project]` (shape in `docs/studio-manifest.md`).

## Portfolio video length

The AI ad portfolio video (`output/ai-ad-portfolio/`) runs about 52 seconds. That is longer than the 15 to 30 second ad window above, on purpose: it is a portfolio walkthrough, not a Meta ad, so the 15-30 s rule does not apply to it.

## Directory structure

- `briefs/` – brand/product briefs (inputs)
- `scripts/` – ad concepts and video scripts
- `output/` – final creative deliverables
