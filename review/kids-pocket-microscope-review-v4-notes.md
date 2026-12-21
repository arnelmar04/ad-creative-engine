# Review v4 (no music): caption position + voice analysis

## Caption position (v3 -> v4)
Safe zone x 120-920, y 290-1440. Caption box height 60 px.
| Clip | v3 top y (% of 1920) | v4 top y (%) |
|---|---|---|
| 1 | 1180 (61.5%) | 1360 (70.8%) |
| 2 | 330 (17.2%) | 1360 |
| 3 | 330 (17.2%) | 1360 |
| 4 | 330 (17.2%) | 1360 |
| 5 | 1400 (72.9%) | 1360 |

One height works for all clips: 1360-1420 (outline/shadow to ~1436, under the 1440 line).
- Clip 1: Dana's chin ~1077-1120, clear.
- Clip 2: lowest face (Juno, 6.9 s) ends ~1320, so 34 px clear; product top ~1470. Tightest spot. (1340 was tried; 20 px from the chin, so raised.)
- Clip 3: screen 944-1200, clear. Caption covers only the product underside / USB port.
- Clip 4: Juno from behind, no face. Caption partly overlaps the mug at 21.3-23 s (not a face, mouth or screen).
- Clip 5: screen 910-1200, clear.
Stills: review/kids-caption-position-check.png (clean frames + preview), review/kids-pocket-microscope-review-v4-caption-stills.png (from the real render).

## v4 render
kids-pocket-microscope-review-v4-nomusic.mp4: 40.167 s, -13.8 LUFS, -1.4 dBTP, report PASS, safe-zone PASS, face-zone clean, limiter worst case 2.35 dB. Only change vs v3: caption.y=1360, overrides=[]. No audio changed.

## Voice analysis (analysis only; pyin F0, centroid, ebur128; mono loudness ~3 dB below stereo)
| Clip | Speaker | F0 median | Centroid | >4 kHz share | Loudness |
|---|---|---|---|---|---|
| 1 | Dana | 211 Hz | 1518 | 0.002 | -24.5 |
| 2 | Juno 0.1-3.85 s | 363 | 1794 | 0.006 | -20.9 |
| 2 | Dana 4.2-7.3 s | 244 | 1397 | 0.001 | -23.0 |
| 3 | narrator | 217 | 1769 | 0.004 | -25.5 |
| 4 | narrator | 193 | 1882 | 0.006 | -27.0 |
| 5 | narrator | 218 | 1391 | 0.001 | -20.7 |

Clip 4 per second F0: 222/195/163/201/189/195/187/138 Hz; centroid 2155/1549/1924/2366/1826/1302/2155/2172; loudness -24.0/-25.9/-27.0/-27.0/-27.4/-28.0/-27.3/-31.4.
Clip 3 per second F0: 225/155/201/247/225/244/244/168.

Finding: the whole of clip 4 differs from the other narrator lines (about 1.9 semitones lower than clip 3 and clip 5, brighter, quietest). There is no single voice change at the sip: before/after the 2.96-3.47 s pause F0 is 195 vs 192 Hz, centroid 1917 vs 1848, spectral difference 2.5 dB RMS (clip 3's own split is 4.4 dB). The MFCC peak at 3.3-3.4 s coincides with the pause (phrase, not voice). Dips at ~2.0-2.5 s and 7.0 s are normal phrase falls.
Awaiting the owner's decision on the voice.
