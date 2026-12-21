# Clip 3 caption height and clip 4 push-in: samples and report (nothing built, final untouched)

Branch off main (`902de5f`). No engine change, no full build, no generation, no MCP, no keys. `output/kids-pocket-microscope/final/kids-pocket-microscope.mp4` is untouched.

## Fix 1: caption height of clip 3: ALREADY 1360 in the merged final. No change made.
Caption top measured in the merged final (caption layer = final frame minus the clean `base.mp4`; glyph tops vary 1360-1365 with the letters):
| Clip | Timeline | Measured caption top y (samples) |
|---|---|---|
| 1 | 0-6.67 | 1362, 1362 |
| 2 | 6.67-13.57 | 1363, 1365 |
| 3 | 13.57-21.27 | 1363 (14.0 s), 1360 (15.5 s), 1363 (17.0 s), 1363 (19.5 s) |
| 4 | 21.27-28.63 | 1361, 1364, 1364 |
| 5 | 28.63-36.67 | 1360, 1363 |
Config: `caption.y` = 1360, `caption.overrides` = [] (empty). No engine rule moves captions off the product (the only caption-position code is `caption.y` plus the optional overrides). The ~19% (y about 330) seen in the CapCut file matches the OLD render 6e5ae3e (`caption.y` 330 for clips 2-4), not the merged final.
Clip 3 at 1360: text sits below the product, on the table and leaf. It does not touch the screen or the three buttons or the USB port in the checked frames (15.5 s and 19.5 s, see below); at most it grazes the lower edge of the orange body. (Stills in the scratchpad were viewed; not committed.)

## Fix 2: push-in on Juno, clip 4
Facts from the clip 4 picture (1080x1920 after the 585x1040 crop at x=55, y=240; clip time, timeline = 21.2667 + clip time - 0.333):
- Mom's hand last seen about 3.3 s clip time. Mug rises and leaves at the top right: sliver visible at 4.02 s, gone by 4.10 s (= timeline 25.03 s). The push-in starts at timeline 25.10 s, after that.
- Juno (grid image `kids-clip4-juno-measure-grid.png`, measured on the picture, +-10 px): hair left edge x 624, hair top y 516, boots bottom y 1770 (figure height about 1254 px), figure axis (hair and coat) x about 850 = 79% across; her hand and the phone reach the right edge of the frame (x 1080). The yellow-colour mask is polluted by the wood table, so these edges were read from the frame, not from the mask. She does not move over time (axis 850 +-5).
- Move: smoothstep ease-in/ease-out from timeline 25.10 s to 26.70 s (1.6 s), then hold to the end of the clip (28.63 s). The zoom is done on the clean base segment only (221 frames), and the captions are rendered afterwards by the same HyperFrames composition, so they are never scaled or moved. Window stays inside the picture at every frame (asserted in the script), and the window is always inside the existing crop.
- Centering limit: with extra zoom z the window can move at most 540(1-1/z) px sideways. Centring Juno (axis 850 to 540) needs 310 px, so **z >= 2.35** (window flush with the right edge, x 620-1080). That is the only way to get her fully centred.

| Sample | extra zoom | window | Juno axis ends at | total upscale from the 720 px source (crop 585 px to 1080 = 1.846x) |
|---|---|---|---|---|
| original | 1.00 | full | 850 (79%) | 1.85x |
| A gentle | 1.30 | x 249-1080, y 330-1807 (830x1477) | 781 (72%) | 2.40x |
| B max centring | 2.35 | x 620-1080, y 480-1297 (460x817) | 539 (50%) | 4.34x |

Problems:
- A: Juno stays whole: hair top y 242, boots bottom y 1872 (48 px above the edge). Only a mild shift (79% to 72%). The yellow coat, shorts and caption: the caption (y 1360-1430) sits on her shorts/knees, as it already does in the final (clip 4 originally: shorts).
- B: Juno is centred, but the window is only 817 px tall (of her 1254): her feet, boots and legs are cut off; only head, shoulders, coat and the top of the shorts show. Hair left edge is only about 9 px from the left window edge (measurement error +-10 px, so a sliver of hair may touch the edge; in the end still it does not). The caption (y 1360-1430) lies on her back/coat. Total upscale 4.34x: visibly soft, her face details (profile, eyelash) are mushy. Table edge and mom: not visible. No mom hair, head or face (window inside the crop).
- A zoom that keeps her WHOLE figure on screen cannot exceed about 1.5x (window height 1254), which moves her axis only to 67%.

## Caption check (4 times before, during, after the zoom; same measurement for the final and for both samples)
Method: the caption layer was rendered by the same HyperFrames composition on flat black and flat white (`cap.html` is byte-identical to the one used in the merged final; sha256 starts 87e4b659e6373a2b), which gives the exact alpha of the captions. Prediction base*(1-alpha)+caption was compared with the rendered frame of the final and of A and B: error 99.9th percentile 11-15 (codec noise) on all 9 times, for all three, so the caption layer in A and B is the same layer as in the final. Caption box from the alpha map: top y 1360-1363, height 63-73 (varies with the letters, line is 1360), x per word group, same for all three. Before zoom (local 2.7 s, 3.6 s): y 1363-1425 and 1363-1429; during (4.10-4.54 s): y 1361-1432 and 1363-1429; after (5.0-7.0 s): y 1362-1429 and 1363-1429. Same values for final, A and B. Table in `kids-clip4-pushin-captioncheck.txt`.
Cues keep their times (audio is not touched; the 8 cue times are in the config unchanged).

## Audio
Samples carry the audio copied (no re-encode) from the merged final for the clip 4 range. The v2 build will copy the whole audio stream of the merged final and compare a checksum.

## Files
`kids-clip4-pushin-A.mp4`, `kids-clip4-pushin-B.mp4` (clip 4 only, 7.367 s, real audio and captions), stills `kids-clip4-pushin-{A,B}-{start,mid,end}.png`, `kids-clip4-pushin-compare-stills.png` (rows original, A, B; columns 0.5 s, 4.53 s, 7.0 s of the clip), scripts `kids-clip4-pushin-zoom.py`, `kids-clip4-pushin-captioncheck.py`, `kids-caption-top-y-measure.py`.
