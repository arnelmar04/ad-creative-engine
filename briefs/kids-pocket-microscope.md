# Brief: Kids Pocket Microscope (TinyLab) Spec Ad

> Anything marked `[PLACEHOLDER: ...]` is a number, claim, or asset the client must confirm. Anything marked UNVERIFIED must not be shown or said as fact until the client proves it. Do not run ads with placeholders unresolved.

## Client
Spec ad for the AI ad portfolio (Arnel Mar Ejandra). No real brand supplied.
Portfolio: link is NOT shown on screen (must avoid). Contact options on the end card: email and WhatsApp.

## Product
TinyLab (placeholder brand name, UNVERIFIED), a handheld digital pocket microscope for kids.
Spec sheet and real product photos: [PLACEHOLDER: to be supplied by the client]. Until then, no product facts beyond the line above.

## Objective
Animated direct-response spec ad for the portfolio. Drive taps on the buy button [UNVERIFIED: conflicts with the "Check my portfolio" CTA, see Gate 1 notes].
Test three hooks on the same body: A boredom, B curiosity, C gift fatigue.
Later: a 15-second cutdown and a 3-minute VSL (not part of this build).

## Target customer
Parents and gift-givers of kids about 6 to 12. Age grade [PLACEHOLDER: confirm on the spec sheet]. The ad speaks to the parent, not the child.

## Offer
48 USD (given in the brief details). Conflicts with "Must avoid: Prices", see Gate 1 notes.
"Free", discount or urgency: UNVERIFIED, kept out of the script.

## Key message
A screen-free gift that turns everyday things into a tiny adventure.
"Screen-free" is UNVERIFIED: a digital microscope may have a screen. Client must confirm.

## Tone
Warm, friendly, quick but not hyper. Bright, clean, reaction-led, with light humor.

## Format
9:16 vertical, 1080x1920, 30 fps, 45 seconds (hard limit). TikTok, Reels, Shorts. Captions on.
Safe box given: x 64 to 888, y 290 to 1248 [reconcile with the engine safe zone, see Gate 1 notes].
Animated 3D family-style ad. Original characters Dana (parent narrator) and Juno (child). Reference images to be generated.
Dana delivers one of three hooks to camera in a sunny kitchen, then voiceover clips show Juno exploring everyday things through the microscope and Dana with a calm coffee. A visual change about every 2 seconds. Price and CTA card at the end (price conflict flagged).
Format id: dr (Direct response). Strategy id: hook-story-offer. Script mode: full.

## Script
Mode full. Owner-approved wording. 5 clips of 8 s. Every spoken clip is exactly 20 words, speech done by about 7.4 s. Hook swap changes clip 1 only; hook B is the lead hook. Fictional product. Concept ad.
- Clip 1 (Dana on camera, hook B): Your kid just found a whole new world inside a single grain of table salt. And honestly, so did I.
- Clip 2 (dialogue, on camera): Juno: "Mom, look! There's a whole world inside this leaf! It's amazing!" Dana: "That's incredible! What else can you find today?"
  - Owner-approved exception: this line is **19 words** (the 20-word rule is relaxed for it). Reason: a cut fix. "Whoa," was cut from Dana's audio, picture and captions; the uploaded clip is untouched (non-destructive cut in `project.json`).
- Clip 3 (narrator voiceover, B-roll, no faces): Meet TinyLab, the pocket microscope for curious kids. Point it at anything you find, and a whole hidden world appears.
- Clip 4 (narrator voiceover, B-roll, no faces): While they hunt for tiny wonders around the house, you finally get to enjoy a calm, quiet cup of coffee.
- Clip 5 (narrator voiceover, B-roll, no faces): TinyLab. A small gift that opens up a big world. Twenty-nine ninety-nine, free shipping, 30-day returns. Tap the button below.

Hook A: Bored again? Winter break is long. Here's a phone-free gift that turns your backyard, bugs and breakfast into an adventure.
Hook C: Most toys get forgotten by Friday. This one gives kids a reason to keep hunting for the next tiny thing.

## End card
CTA: "Tap the button below to get yours." (tap-cta). No portfolio CTA, no email/WhatsApp, no URL. Price $29.99 (owner decision; 48 USD ignored). Small text near the end: "Concept ad. Fictional product."

## Mandatory
- Hooks A (boredom), B (curiosity), C (gift fatigue) on the same body.
- CTA: tap-cta, "Tap the button below to get yours."
- Captions on from frame 0.

## Must avoid
- The portfolio link on screen.
- Promises of results.
- (Price rule lifted by the owner: $29.99 is shown.)
- The words "hire me".
- ElevenLabs by name.
- Invented testimonials. Dana and Juno are AI characters, never presented as real customers.
- "screen-free": use "phone-free" (the product has its own 2.4-inch screen, owner statement).
- Claims needing client proof, marked UNVERIFIED: free shipping, 30-day returns, $29.99, 2.4-inch screen, "most toys get forgotten by Friday".

## Rights
Likeness, voice, music, footage, fonts: [PLACEHOLDER: owner to state what is owned or licensed]. Dana and Juno are original characters (owner's statement, not checkable here). Not checked.

## Look
Not chosen yet. Picked in step 5. No graphics designed or built before then.

## Deadline
[PLACEHOLDER]

## Sound and font rights (as of the kid-friendly look)
- **Sound files** (`.claude/skills/media-use/audio/assets/sfx/`: sparkle, ping, pop, click, chime, used for the 6 cues): the folder's `CREDITS.md` says all files come from Pixabay and are used under the Pixabay Content License (commercial use, modification, no attribution required). That is the folder's own statement; **not independently verified** (no source URLs per file). Treat as "rights stated by the bundled credits file, unverified" until the owner confirms.
- **Font:** Fredoka, uploaded by the owner as `assets/kids-pocket-microscope/brand/Fredoka.ttf` with `OFL.txt` (SIL Open Font License). Not yet in the repo when this note was written; the build stops with a clear message until the file is there.
- Likeness, voice and footage rights remain unchecked (AI-generated characters, owner-generated clips).

## Voice-separation test (clip 4 only, not used in the video)
- Tool: `audio-separator` 0.49.1 (installed in a sandbox venv, not in the repo). Model: `UVR-MDX-NET-Voc_FT.onnx` (UVR / MDX-Net, downloaded from the package's GitHub models release).
- License: the package states MIT; it says UVR-trained models should be credited to UVR and its developers under the MIT license. **Unverified, from the package's own docs** (the model's own license was not independently checked).
- Result: the source clips contain no music bed, and on clip 4 the model removed part of the voice (see review/clip4-before-720.mp4 and clip4-after-720.mp4). Nothing from it is used in the video.
