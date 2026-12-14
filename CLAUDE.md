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

## Directory structure

- `briefs/` – brand/product briefs (inputs)
- `scripts/` – ad concepts and video scripts
- `output/` – final creative deliverables
