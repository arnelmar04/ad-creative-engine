# kids-pocket-microscope-v2 (push-in A on clip 4)
New file `output/kids-pocket-microscope/final/kids-pocket-microscope-v2.mp4` (31,577,443 bytes, sha256 1a87eae1d7511a00ad5fb41305e2310ede3d8930bc72c4a38dc5ecaf2af45596). The merged final `kids-pocket-microscope.mp4` is untouched. Only the clip 4 picture (frames 638-858, timeline 21.267-28.633 s) differs; no engine change, no full build; clip 3 unchanged.

Push-in A: extra zoom 1.3x, smoothstep ease-in/ease-out from 25.10 s to 26.70 s (after the mug leaves the frame at 25.03 s), then hold; window x 249-1080, y 330-1807, inside the 585x1040 crop; total upscale from the 720 px source 2.40x. Captions are rendered by the same composition after the zoom, so they are not scaled or moved.

## Verification
| Check | Result |
|---|---|
| Audio stream checksum (packet copy), merged final vs v2 | identical, MD5 68875c04784dd9dee2bf8596a9c20ef0 |
| Decoded audio PCM md5 | identical, 8a01c537392cf7112c96f084a7efe643 |
| Frames outside clip 4 (0-637 = clips 1, 2, 3; 859-1204 = clip 5 and end hold) | per-frame md5 identical on all 984 frames; SSIM 1.000000 for both ranges |
| Frames that differ | exactly 221 (638-858 = clip 4) |
| Clip 4 frames before the zoom (638-749) | SSIM 0.9868 against the merged final (re-encoded segment, same picture) |
| Duration | 40.167 s, 1205 frames (as the merged final) |
| Loudness / true peak | -13.8 LUFS, LRA 2.6 LU, -1.4 dBTP: unchanged (engine report says true peak -1.4 dBTP, max -1) |
| Safe-zone and face-zone check (engine report on v2) | PASS; REPORT: PASS |
| Caption top y on clip 4 before, during, after the zoom | same caption layer; alpha-layer box top y 1360-1363 at all 9 times (1363 before, 1361-1363 during, 1362-1363 after); core caption pixels match the flat-render layer equally in the final and v2 (error 19-30 both) |
| Decodes without errors | yes |
Cue times and audio unchanged (audio stream copied whole).
