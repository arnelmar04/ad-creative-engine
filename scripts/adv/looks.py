"""Looks A, B, C (Look D is the original and lives in graphics.py untouched).

    A  liquid glass            frosted translucent panels, backdrop blur 60 px, 2 px specular edge, radius 68
    B  smoked glass, champagne dark glass, backdrop blur 40 px, 1 px champagne hairline, radius 56, light type
    C  editorial type          no panels: large light type, hairlines between rows, a soft dark scrim behind the text only

A and B keep Look D's layouts and re-skin them with the CSS below (every rule is `!important` because the scenes carry inline
styles). C has its own layouts (scene_*_c functions in graphics.py). Colours that Look D hard-codes in amber (#FFB84D) are swapped for
the look's accent. The backdrop blur only works because the panels live in the same document as the avatar video.
"""
LOOKS = ("A", "B", "C", "D")
YELLOW = "#FFD27A"       # the caption yellow
CHAMPAGNE = "#E6C98F"
RADIUS = {"A": 68, "B": 56}


def accent(C, look):
    return {"A": YELLOW, "B": CHAMPAGNE, "C": YELLOW}.get(look, C["colors"]["accent"])


def rgb(hexcol):
    h = hexcol.lstrip("#")
    return ", ".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def recolor(text, look, acc):
    """Swap Look D's amber for the look's accent in generated HTML / CSS / JS."""
    if look == "D":
        return text
    return text.replace("#FFB84D", acc).replace("rgba(255,184,77,", f"rgba({rgb(acc)},").replace("#34C759", acc)   # toggles use the accent, not iOS green


CSS_A = """
.cap { background: linear-gradient(135deg, rgba(255,255,255,0.24) 0%, rgba(255,255,255,0.15) 45%, rgba(255,255,255,0.14) 100%) !important;
  -webkit-backdrop-filter: blur(60px) saturate(1.2); backdrop-filter: blur(60px) saturate(1.2);
  border: 2px solid rgba(255,255,255,0.34) !important;
  box-shadow: inset 0 2px 0 rgba(255,255,255,0.85), inset 0 -1px 0 rgba(255,255,255,0.16), 0 22px 60px rgba(0,0,0,0.28) !important; }
.ct { text-shadow: 0 1px 12px rgba(0,0,0,0.35); }
.ico { background: rgba(255,255,255,0.18) !important; border: 1px solid rgba(255,255,255,0.5) !important; box-shadow: inset 0 1px 0 rgba(255,255,255,0.7); }
.dot { border-color: rgba(255,255,255,0.7) !important; }
.sp { color: #05060A; }
[style*="#1A1D26"], [style*="#12141C"] { background: rgba(255,255,255,0.18) !important; border-color: rgba(255,255,255,0.5) !important; }
[style*="#2A2D38"] { background: rgba(255,255,255,0.3) !important; }
[id$="-bn"] { background: rgba(255,210,122,0.34) !important; border-color: rgba(255,255,255,0.5) !important; }
[id$="-bn"] div { color: #FFFFFF !important; text-shadow: 0 1px 12px rgba(0,0,0,0.4); }
"""

CSS_B = """
.cap { background: rgba(6,8,13,0.66) !important; -webkit-backdrop-filter: blur(40px); backdrop-filter: blur(40px);
  border: 1px solid rgba(230,201,143,0.45) !important; box-shadow: 0 22px 60px rgba(0,0,0,0.4) !important; }
.lbl { font-weight: 300 !important; letter-spacing: 0 !important; }
.sp { background: transparent !important; color: #E6C98F !important; text-transform: uppercase; letter-spacing: 0.24em; font-weight: 500 !important;
  font-size: 26px !important; padding: 0 !important; border-radius: 0 !important; }
.ico { background: rgba(230,201,143,0.1) !important; border: 1px solid rgba(230,201,143,0.45) !important; }
.dot { border-color: rgba(230,201,143,0.6) !important; }
[style*="#1A1D26"], [style*="#12141C"] { background: rgba(230,201,143,0.1) !important; border-color: rgba(230,201,143,0.45) !important; }
[style*="#2A2D38"] { background: rgba(255,255,255,0.18) !important; }
[id$="-bn"] { background: rgba(230,201,143,0.18) !important; border-color: rgba(230,201,143,0.6) !important; }
[id$="-bn"] div { color: #E6C98F !important; }
[style*="font-size:28px;font-weight:500"] { text-transform: none; }
"""

# C: the .cap boxes are invisible (they only carry the scene's grow/shrink motion); a soft dark scrim sits behind the text.
CSS_C = """
.cap { background: radial-gradient(ellipse 62% 74% at 50% 50%, rgba(0,0,0,0.62) 0%, rgba(0,0,0,0.5) 52%, rgba(0,0,0,0) 100%) !important;
  border: 0 !important; box-shadow: none !important; }
.ct { text-shadow: 0 1px 14px rgba(0,0,0,0.55); }
.k { font-size: 28px; font-weight: 600; letter-spacing: 0.26em; text-transform: uppercase; color: #FFD27A; line-height: 1; white-space: nowrap; }
.h { font-weight: 300; letter-spacing: -0.025em; line-height: 1.02; color: #FFFFFF; }
.h b { font-weight: 800; display: inline-block; line-height: 1; }
.hl { border-bottom: 1px solid rgba(255,255,255,0.85); }
.body { font-size: 38px; font-weight: 300; color: #FFFFFF; }
.body b { font-weight: 700; }
"""

CSS = {"A": CSS_A, "B": CSS_B, "C": CSS_C}
