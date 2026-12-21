# Clip 4 face fix: crop test (test only; not in the build, final not rebuilt)

Source `review/kids-clip4-new.mp4` (720x1280, 24 fps, 8.000 s). Measured on all 192 frames.

## 1. Where the head shows
- Woman's hair/head at the top-right edge: **frames 21 to 67 = 0.875 s to 2.79 s** (first hair pixels at 0.875 s; last at 2.79 s).
- Face (eyebrow, eye, nose, mouth) in profile: about **1.2 s to 2.1 s**.
- Largest extent (about 1.67-1.79 s): leftmost point **x = 616**, lowest point **y = 233** (mouth/jaw), in 720x1280 pixels. Measured at half resolution, so +-2 px; I used +-8 px margin.

## 2. Smallest crop, anchored left and bottom (what you asked)
A window x 0..720s, y 1280(1-s)..1280 clears the head only if its right edge is left of x = 616, or its top is below y = 233.
- By width: s <= 0.844. Crop **608 x 1081 at x=0, y=199 = 84.4% of the frame** (15.6% removed from the right and from the top). Total upscale to 1080x1920: **1.776x** (the usual 720 to 1080 is 1.5x).
- By height only: s <= 0.809 (crop 583 x 1037), which is a bigger crop and cuts even more on the right.

**Result: it does not work.** In the 608-wide window:
- Juno's right side is cut: her yellow coat reaches x = 609-615 and the TinyLab product in her hand reaches x = 631-633 (outside the window from about 0.0 s to the end, nearly every frame).
- The hand at the mug is cut at about 3.0 s (x to about 613 and beyond), and the mug is cut at about 3.0-3.5 s (x 560-710).
- The head is removed in every frame, so the fault is the right edge only.
- See `review/kids-clip4-new-leftbottom-crop-map.png` (red = cut away) and `review/kids-clip4-new-cropped-leftbottom-fails.mp4` (this crop, kept as evidence; do not use).

## 3. A crop that works: anchored to the bottom, offset from the left
- Window **585 x 1040, x = 55, y = 240** (`crop=585:1040:55:240`) = **81.25% of the frame** (18.75% removed). Total upscale to 1080x1920: **1.846x**.
- Top edge y = 240 is below the lowest head pixel (233); left edge x = 55 is left of the mug (mug starts at about x = 80); right edge x = 640 is right of the product (633) and Juno (615).
- Kept inside the frame: Juno and the product in her hand (all frames), the mug (until it rises out of the top-right at about 3.5-4.0 s), the hand on the handle with the fingers through the loop (1.4-3.0 s), the steam.
- Lost: the top 240 px (ceiling, upper cabinet tops), 55 px on the left, 80 px on the right. The sage-green sleeve and arm stay (they are the arm, not the head). The mug leaves the frame about 0.3-0.5 s earlier than in the original, because the top edge is lower.
- Numeric check: dark (hair) pixels in the crop's top band on frames 0.6-3.1 s: **0**. Visual check at the six head times: no hair, no face (`review/kids-clip4-new-crop-test-*.png`, left = before with the crop in green, right = after).
- Cost: the picture is upscaled 1.85x from a 720 px source, so it is softer than the original (judge on the file). The product on Juno's hand is slightly larger on screen.

## Files
- `review/kids-clip4-new-cropped.mp4` (the working crop, 1080x1920, audio copied unchanged)
- `review/kids-clip4-new-cropped-leftbottom-fails.mp4` (left+bottom anchored, evidence only)
- `review/kids-clip4-new-crop-test-1..6-<t>s.png` (before | after at 1.0, 1.25, 1.5, 1.75, 2.0, 2.5 s)
- `review/kids-clip4-new-cropped-stills-0.5s.png`, `review/kids-clip4-new-leftbottom-crop-map.png`
