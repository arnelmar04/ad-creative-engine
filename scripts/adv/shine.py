"""Shine sweep: a soft diagonal band of warm white that crosses the product once, only on the product's pixels.

project.json:
  "shine": {
    "color": "#FFF6EC", "opacity": 0.4, "width_pct": 12, "angle_deg": 20, "seconds": 0.6,
    "sweeps": [
      {"id": "clip3", "line": 3, "start_s": 0.2, "mask_s": 0.5, "mask": {...}},        # seconds into the SOURCE clip (the product rests), static mask from the frame at mask_s
      {"id": "end",   "at": "end_hold", "start_s": 0.5, "mask": {...}}                  # seconds into the end hold; mask from the last speech frame, follows the push-in
    ]}
  mask: {"buttons": [[[cx, cy], [ax, ay], angle], ...]   # excluded ellipses (the three buttons)
         "seeds": [[x, y], ...]                          # points on the off-white faceplate / ring (flood fill)
         "exclude": [[[x, y], ...], ...]                 # polygons kept out of the mask (hand, thumb)
         "ring_boxes": [[x0, y0, x1, y1], ...]           # small boxes where the white lens ring is searched
         "screen_extra": [[x, y], ...]}                  # extra points for the screen hull

Product mask = the coral body (lit, shaded and dark underside), the pale rim, the off-white faceplate and the lens ring, minus the screen (black bezel and glass),
minus the buttons, minus anything in `exclude`. The band is added with alpha = opacity * profile * mask_soft, and mask_soft is zero outside the hard mask,
so every pixel outside the mask is left exactly as it was."""
import numpy as np
import cv2

K = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))


def _ell(shape, c, ax, ang=0):
    m = np.zeros(shape, np.uint8)
    cv2.ellipse(m, (int(c[0]), int(c[1])), (int(ax[0]), int(ax[1])), ang, 0, 360, 1, -1)
    return m


def product_mask(bgr, mc, grow_buttons=6, grow_screen=8):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h, s, v = [hsv[..., i].astype(int) for i in range(3)]
    coral = (((h <= 9) & (s >= 110) & (v >= 85)) | ((h <= 12) & (s >= 118) & (v >= 150))).astype(np.uint8)
    excl = np.zeros_like(coral)
    for p in mc.get("exclude", []):
        cv2.fillPoly(excl, [np.array(p, np.int32)], 1)
    coral[excl > 0] = 0
    coral = cv2.morphologyEx(coral, cv2.MORPH_OPEN, K(5))
    n, lab, st, _ = cv2.connectedComponentsWithStats(coral, 8)
    keep = np.zeros_like(coral)
    for i in range(1, n):
        if st[i, 4] > 4000:
            keep |= (lab == i).astype(np.uint8)
    offc = ((s <= 60) & (v >= 170) & (h >= 5) & (h <= 26)).astype(np.uint8)
    offc[excl > 0] = 0
    _, ll, _, _ = cv2.connectedComponentsWithStats(offc, 8)
    fp = np.zeros_like(coral)
    for x, y in mc.get("seeds", []):
        if ll[y, x] > 0:
            fp |= (ll == ll[y, x]).astype(np.uint8)
    rimp = ((h <= 13) & (s >= 60) & (v >= 200) & (cv2.dilate(fp | keep, K(45)) > 0)).astype(np.uint8)
    keep = keep | fp | cv2.morphologyEx(rimp, cv2.MORPH_OPEN, K(3))
    pts = np.argwhere(keep > 0)[:, ::-1].astype(np.int32)
    sf = np.zeros_like(coral)
    cv2.fillPoly(sf, [cv2.convexHull(pts)], 1)
    wood = ((h >= 13) & (s >= 50) & (coral == 0)).astype(np.uint8)    # table and wall: hue beyond coral and saturated; the off-white faceplate has S < 50
    ring = np.zeros_like(coral)
    for rx0, ry0, rx1, ry1 in mc.get("ring_boxes", []):
        sub = np.zeros_like(coral); sub[ry0:ry1, rx0:rx1] = 1
        ring |= (((s <= 95) & (v >= 140) & (h >= 8) & (h <= 30)).astype(np.uint8) & sub)
    ring = cv2.morphologyEx(ring, cv2.MORPH_CLOSE, K(7)); ring = cv2.morphologyEx(ring, cv2.MORPH_OPEN, K(3))
    sf[wood > 0] = 0
    sf |= ring
    sf = cv2.morphologyEx(sf, cv2.MORPH_OPEN, K(7))
    n3, lab3, st3, _ = cv2.connectedComponentsWithStats(sf, 8)
    sf = (lab3 == 1 + int(np.argmax(st3[1:, 4]))).astype(np.uint8)
    cc, _ = cv2.findContours(sf, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    sf = np.zeros_like(coral); cv2.drawContours(sf, cc, -1, 1, -1)
    sf = cv2.morphologyEx(sf, cv2.MORPH_CLOSE, K(15))
    dark = ((v < 115) & (s < 135) & (sf > 0)).astype(np.uint8)         # neutral black glass of the bezel (the coral underside has S > 150)
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, K(5))
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(dark, 8)
    bez = np.zeros_like(coral)
    for i in range(1, n2):
        if st2[i, 4] > 1500:
            bez |= (lab2 == i).astype(np.uint8)
    bp = np.argwhere(bez > 0)[:, ::-1].astype(np.int32)
    screen = np.zeros_like(coral)
    if len(bp):
        if mc.get("screen_extra"):
            bp = np.vstack([bp, np.array(mc["screen_extra"], np.int32)])
        cv2.fillPoly(screen, [cv2.convexHull(bp)], 1)
    screen = cv2.dilate(screen, K(2 * grow_screen + 1))
    sf[((h >= 9) & (v < 120)) > 0] = 0                                  # cast shadow on the table (the coral underside has hue <= 8)
    btn = np.zeros_like(coral)
    for c, ax, ang in mc.get("buttons", []):
        btn |= _ell(coral.shape, c, (ax[0] + grow_buttons, ax[1] + grow_buttons), ang)
    m = sf.copy(); m[screen > 0] = 0; m[btn > 0] = 0; m[excl > 0] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, K(5))
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.0) > 0.5       # smooth the edge
    return m.astype(np.uint8), dict(screen=screen, buttons=btn, silhouette=sf)


def _ease(u):
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


class Sweep:
    """Alpha map (H, W float32) of the band at frame i of n, already multiplied by the soft product mask (exactly 0 outside the hard mask)."""

    def __init__(self, mask, cfg, n):
        self.n = n; self.mask = mask
        ys, xs = np.nonzero(mask)
        self.bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
        x0, y0, x1, y1 = self.bbox
        self.bw = (x1 - x0) * cfg.get("width_pct", 12) / 100.0
        th = np.deg2rad(cfg.get("angle_deg", 20.0))
        self.cos, self.sin = np.cos(th), np.sin(th)
        corners = [(x, y) for x in (x0, x1) for y in (y0, y1)]
        us = [x * self.cos + y * self.sin for x, y in corners]
        self.u0, self.u1 = min(us) - self.bw / 2, max(us) + self.bw / 2
        self.opacity = cfg.get("opacity", 0.4)
        c = cfg.get("color", "#FFF6EC").lstrip("#")
        self.tint = np.array([int(c[4:6], 16), int(c[2:4], 16), int(c[0:2], 16)], np.float32)   # BGR
        soft = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.5)
        self.soft = soft * (mask > 0)                                    # zero outside the hard mask
        H, W = mask.shape
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.u = xx * self.cos + yy * self.sin

    def alpha(self, i):
        p = _ease((i + 0.5) / self.n)
        c = self.u0 + (self.u1 - self.u0) * p
        d = (self.u - c) / self.bw
        prof = np.where(np.abs(d) < 0.5, np.cos(np.pi * d) ** 2, 0.0).astype(np.float32)
        return self.opacity * prof * self.soft

    def apply(self, img, i):
        """img float32 BGR (H, W, 3) -> new float32 image; unchanged where the mask is 0."""
        a = self.alpha(i)[..., None]
        return img * (1 - a) + self.tint * a
