#!/usr/bin/env python3
"""Static foreground of the avatar set: microphone, its stand and boom arm, the laptop lid. The camera is locked (background shift 0.2 px in the intake), so these never move.
Coarse polygons (drawn by eye on a grid, 720x1280 source pixels) are snapped to the real edges with GrabCut on clip 1 frame 0. Saves .build/firstcut/static-mask.png."""
import cv2, numpy as np, subprocess, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; O = ROOT / ".build/firstcut"
def frame0(n=1):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(O / f"video/clip{n}.mkv"), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(1280, 720, 3).copy()
MIC = [(66, 948), (150, 866), (232, 826), (262, 824), (279, 846), (279, 885), (258, 900), (232, 912), (222, 935), (208, 962), (188, 985), (170, 1001), (110, 1006), (78, 992), (66, 968)]
STAND = [(163, 990), (214, 962), (225, 1000), (214, 1118), (190, 1138), (160, 1138)]
ARM = [(0, 1038), (150, 1083), (188, 1092), (188, 1138), (150, 1142), (0, 1090)]
LAP = [(137, 1202), (143, 1197), (565, 1197), (574, 1203), (575, 1280), (135, 1280)]
def build():
    im = frame0(); H, W = im.shape[:2]; poly = lambda p: cv2.fillPoly(np.zeros((H, W), np.uint8), [np.array(p, np.int32)], 255)
    coarse = np.maximum.reduce([poly(MIC), poly(STAND), poly(ARM)]); k = np.ones((3, 3), np.uint8)
    inner = cv2.erode(coarse, np.ones((9, 9), np.uint8)); outer = cv2.dilate(coarse, np.ones((15, 15), np.uint8))
    gc = np.full((H, W), cv2.GC_BGD, np.uint8); gc[outer > 0] = cv2.GC_PR_BGD; gc[coarse > 0] = cv2.GC_PR_FGD; gc[inner > 0] = cv2.GC_FGD
    bg = np.zeros((1, 65)); fg = np.zeros((1, 65)); cv2.grabCut(im, gc, None, bg, fg, 6, cv2.GC_INIT_WITH_MASK)
    snapped = ((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD)).astype(np.uint8) * 255
    snapped = cv2.morphologyEx(snapped, cv2.MORPH_OPEN, k); snapped = cv2.morphologyEx(snapped, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    m = np.maximum(snapped, poly(LAP)); cv2.imwrite(str(O / "static-mask.png"), m)
    ov = im.copy(); cnt, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(ov, cnt, -1, (0, 255, 255), 1); cv2.imwrite(str(O / "static-overlay.png"), ov)
    return m
if __name__ == "__main__": build()
