# Brief: Brief to Ad (VSL, about 45 seconds)

> Anything marked `[PLACEHOLDER: ...]` is a number, claim, or asset the brand must confirm before launch. Do not run ads with placeholders unresolved.
> Project name `brief-to-ad` was chosen by Claude because the request left `[project-name]` unfilled. UNVERIFIED: confirm or rename.

## Client
Arnel Mar Ejandra, AI video ad specialist.
Website: [PLACEHOLDER: none given] (portfolio link must not appear on screen).

## Product
A done-for-you AI video ad service. The client's existing creative brief goes in, and a finished short video ad comes out.

## Objective / goal
The viewer sends Arnel their existing brief (a PDF, a doc or a message).

## Target customer
Founders, marketers and agencies at DTC and e-commerce brands who already have a creative brief and need it turned into a finished video ad quickly.

## Offer
Send your brief and see what the ad can look like. No price is stated in the video. [PLACEHOLDER: whether the sample is free. Not stated, so the video must not say "free".]

## Key message
Your brief goes in, a finished ad comes out, and nothing gets lost in between.

## Tone
Calm, confident, direct and grounded. Masculine, deep, steady voice. No hype. Never "hire me".

## Format and strategy (supplied)
- Format: Video sales letter (`vsl`). Steps: Hook, Problem and stakes, New perspective, Solution or mechanism, Evidence, Objections, Offer, CTA.
- Strategy: PAS (`pas`). Beats: Name the problem, Make it hurt a little, Present the solution, One clear next step.
- Script mode: write all (updated at Gate 1 approval). Kept from the client: key message, offer line, CTA, must-say and must-avoid rules.
- Look: D (Dynamic Island capsules).
- Build status: needs-build-support (see `projects/brief-to-ad/` notes after gate 1).

## Platform and size
TikTok, Reels, Shorts. 9:16, 1080x1920, 30 fps, about 45 s (usually 15 to 60 s). Everything inside the safe box x 65 to 888, y 290 to 1250. Captions on, word by word, on screen from frame 0.
Avatar: studio avatar clips made by Arnel, at the work table, looking at the camera.

## Supplied direction (kept word for word)
- Hook idea: the brief sitting idle while it waits on an editor, a studio and a shoot, delivered by the studio avatar at an unhurried pace.
- Call to action: "Check my portfolio", at the end, with email and WhatsApp as the contact options.
- No background music.

## Mandatory
- CTA line "Check my portfolio" at the end, with email and WhatsApp as the contact options.
- Logos (Claude, FFmpeg, HyperFrames, Groq) used exactly as supplied, from the inbox. Never redrawn.

## Must avoid
- The portfolio link or any URL on screen.
- Promises of results.
- Prices.
- The words "hire me".
- Naming ElevenLabs.
- Invented testimonials, reviews, stats, client logos, awards or guarantees.
- Presenting the AI avatar as a real customer.
- Background music and B-roll.

## Proof points
Real only. None supplied beyond the toolkit logos (Claude, FFmpeg, HyperFrames, Groq). "Evidence" step must use only these, the portfolio (referred to, not linked) and the working process. Claims that need proof from the client: none flagged.

## Rights
UNVERIFIED: likeness and voice of the studio avatar (made by Arnel), logo usage terms, fonts. Claude cannot see licences or releases.

## Deadline
[PLACEHOLDER]

## Hook options (Gate 2, revision 2)
- A (problem, recommended): "Your brief is sitting idle." 5 words, 2.0 s.
- B (curiosity): "Your brief isn't the slow part." 6 words, 2.4 s.
- C (direct): "Brief in. Finished ad out." 5 words, 2.0 s.
- D (client wording, direct question): "You already wrote the brief. So why isn't the ad made?" 11 words, 4.4 s. Over the 3 s and 10-word hook limit; its first sentence lands at 2.0 s.

## Script (approved, hook A, every spoken line is 16 to 20 words)
- 0-7s: Your brief is sitting idle. It's waiting on an editor, a studio, and a shoot before anything moves.
- 7-14s: Each handoff adds more waiting, and every wait pushes the ad you already planned further from going live.
- 14-22s: You've already done the hard part. The brief is written. It shouldn't take three more handoffs to become an ad.
- 22-30s: Here's what I do instead. Your brief goes in, a finished ad comes out, and nothing gets lost in between.
- 30-38s: Send it however you have it: a PDF, a doc, or a message, and I handle the rest.
- 38-45s: Send your brief and see what the ad can look like. Check my portfolio, then email or WhatsApp me.

## Build option (chosen at Gate 2, revision 2)
Add only two scene types: `idle-brief` and `brief-to-ad-reveal`. Reuse `drag-drop-file`, `toolkit` and `end-card`. No stakes card, no objection card.
