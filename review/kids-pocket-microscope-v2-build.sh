#!/bin/bash
# How kids-pocket-microscope-v2.mp4 was made (no engine change, no full build). F = merged final, S = 638/30 s (21.2667), E = 859/30 s (28.6333).
# 1. zoom the clean clip 4 base segment (lossless): python3 kids-clip4-pushin-zoom.py base.mp4 segA_ll.mp4 1.3 249.23 330 25.1 1.6 0
# 2. put it into a copy of base.mp4 (overlay between S and E, crf 6), render ONLY S-E with the same HyperFrames captions composition:
#    hyperframes render . -o render_A_final.mp4 --start 21.2666667 --end 28.6333333
# 3. encode that segment like the engine's mux: libx264 -preset slow -crf 17 -pix_fmt yuv420p -r 30  -> seg4.mp4 (221 frames)
# 4. splice with stream copy at the keyframes of the merged final (frames 638 and 859 are keyframes) and copy the audio stream whole:
ffmpeg -y -i "$F" -map 0:v -c copy -an -frames:v 638 p1.mp4
ffmpeg -y -ss 28.6333333 -i "$F" -map 0:v -c copy -an p3.mp4
printf "file p1.mp4\nfile seg4.mp4\nfile p3.mp4\n" > list.txt
ffmpeg -y -f concat -safe 0 -i list.txt -c copy -an video_only.mp4
ffmpeg -y -i video_only.mp4 -i "$F" -map 0:v -map 1:a -c copy -movflags +faststart kids-pocket-microscope-v2.mp4
