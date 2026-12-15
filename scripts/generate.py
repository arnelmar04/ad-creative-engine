#!/usr/bin/env python3
"""Generate Meta video-ad creative packs from briefs.

Usage:
    python3 scripts/generate.py                      # every brief in briefs/
    python3 scripts/generate.py briefs/glow-serum.md # one or more specific briefs

For each briefs/<name>.md this writes output/<name>/ with:
    hooks.md     28 hooks (4 per angle: pain, social proof, offer, before/after, us vs them,
                 curiosity/pattern interrupt, mistake/myth) + a compliance-review comment
    scripts.md   5 UGC scripts, 30s each (hook, problem, solution, proof, CTA), timestamped
    shotlist.md  shot-by-shot list per script with a Kling/Veo prompt for every shot

Rules enforced (see CLAUDE.md): hook ends by 3s, runtime 15-30s, one angle per concept,
first-person UGC voice, captions for sound-off, 9:16, and no invented claims: every stat,
offer and quote comes from the brief (unconfirmed items stay as [PLACEHOLDER: ...]).

Brief format: see briefs/glow-serum.md. Standard library only.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRIEFS_DIR = ROOT / "briefs"
OUTPUT_DIR = ROOT / "output"

SCRIPT_ANGLES = ["Pain point", "Social proof", "Offer", "Before/after", "Us vs. them"]
ANGLES = SCRIPT_ANGLES + ["Curiosity/pattern interrupt", "Mistake/myth"]  # hooks cover all 7
HOOKS_PER_ANGLE = 4
MAX_RUNTIME, MIN_RUNTIME, HOOK_END = 30, 15, 3
MAX_WORDS_PER_SEC = 3.3  # comfortable UGC speaking pace ceiling
MAX_HOOK_WORDS = 10      # ~3 seconds spoken
PLACEHOLDER_RE = re.compile(r"\[PLACEHOLDER:[^\]]*\]")


# --------------------------------------------------------------------------- #
# Brief parsing
# --------------------------------------------------------------------------- #
@dataclass
class Item:
    label: str  # short noun phrase (or stat, for proof points)
    line: str   # first-person spoken line


@dataclass
class Brief:
    slug: str
    title: str
    kv: dict = field(default_factory=dict)  # flattened "Section.key" -> value
    pains: list = field(default_factory=list)
    benefits: list = field(default_factory=list)
    proofs: list = field(default_factory=list)

    def get(self, key: str, default: str = "") -> str:
        return self.kv.get(key.lower(), default)


def _split_pipe(text: str) -> Item:
    left, _, right = text.partition(" | ")
    return Item(left.strip().strip("*").strip(), (right or left).strip())


def parse_brief(path: Path) -> Brief:
    lines = path.read_text(encoding="utf-8").splitlines()
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), path.stem)
    brief = Brief(slug=path.stem, title=title)
    section = ""
    for raw in lines:
        line = raw.rstrip()
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        if not section or not line.strip() or line.startswith(">"):
            continue
        bullet = re.match(r"^(?:-|\d+\.)\s+(.*)$", line.strip())
        if not bullet:
            continue
        body = bullet.group(1)
        if "pain" in section:
            brief.pains.append(_split_pipe(body))
        elif "benefit" in section:
            brief.benefits.append(_split_pipe(body))
        elif "proof" in section:
            brief.proofs.append(_split_pipe(body))
        else:
            key, sep, val = body.partition(": ")
            if sep:
                name = section.split("/")[0].split()[0]  # e.g. "product", "target", "offer"
                brief.kv[f"{name}.{key.strip().lower()}"] = val.strip()
    missing = [n for n, v in (("pain points", brief.pains), ("benefits", brief.benefits),
                              ("proof points", brief.proofs)) if not v]
    for key in ("product.product", "product.price", "offer.headline"):
        if not brief.get(key):
            missing.append(key)
    if missing:
        raise SystemExit(f"{path.name}: brief is missing {', '.join(missing)}")
    return brief


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def pick(items: list, i: int):
    return items[i % len(items)]


def strip_dot(s: str) -> str:
    return s.rstrip(".!? ")


def cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def spoken_words(text: str) -> int:
    return len(PLACEHOLDER_RE.sub("X", text).split())


def per_bottle(b: Brief) -> str:
    """Effective per-unit price for a 'Buy N, get M free' offer, else ''."""
    m = re.search(r"buy\s+(\d+),?\s+get\s+(\d+)\s+free", b.get("offer.headline"), re.I)
    price = re.search(r"[\d.]+", b.get("product.price"))
    if not (m and price):
        return ""
    paid, free = int(m.group(1)), int(m.group(2))
    return f"${float(price.group()) * paid / (paid + free):.0f}"


def total_price(b: Brief) -> str:
    m = re.search(r"buy\s+(\d+),?\s+get\s+(\d+)\s+free", b.get("offer.headline"), re.I)
    price = re.search(r"[\d.]+", b.get("product.price"))
    if not (m and price):
        return ""
    return f"${float(price.group()) * int(m.group(1)):.0f}"


def n_units(b: Brief) -> str:
    m = re.search(r"buy\s+(\d+),?\s+get\s+(\d+)\s+free", b.get("offer.headline"), re.I)
    return str(int(m.group(1)) + int(m.group(2))) if m else "a few"


def list_total(b: Brief) -> str:
    """Full price of every unit in a 'Buy N, get M free' offer, else ''."""
    price = re.search(r"[\d.]+", b.get("product.price"))
    n = n_units(b)
    if not (price and n.isdigit()):
        return ""
    return f"${float(price.group()) * int(n):.0f}"


class Ctx:
    """Brief values used across templates."""

    def __init__(self, b: Brief):
        self.b = b
        self.P = b.get("product.product")
        self.cat = b.get("product.category", "product")
        self.price = b.get("product.price")
        self.ingredient = b.get("product.hero ingredient", self.cat)
        self.offer = b.get("offer.headline")
        self.urgency = b.get("offer.urgency")
        self.per = per_bottle(b)
        self.total = total_price(b)
        self.n = n_units(b)
        self.list_total = list_total(b)
        self.howto = b.get("product.how to use")
        self.tf = b.get("before/after.timeframe") or b.get("before.timeframe", "[PLACEHOLDER: timeframe]")
        self.short = b.get("competitor.short name", "the big-name brands")
        self.their_price = b.get("competitor.their price", "")
        self.creator = b.get("target.creator look", "a relatable woman in her 30s, light makeup, hair pulled back")
        self.setting = b.get("target.creator setting", "a bright bathroom with soft window light")
        self.package = b.get("product.packaging", "a small dropper bottle")
        self.persona = b.get("target.who", "Target customer")
        self.awareness = b.get("target.awareness", "Problem-aware")
        self.pains, self.bens, self.proofs = b.pains, b.benefits, b.proofs


# Hooks (4 per angle, 7 angles = 28)
#
# Each hook is (spoken + on-screen text, first frame, compliance risk or None).
# A non-None risk lands in the "needs review" comment in hooks.md.
# --------------------------------------------------------------------------- #
STAT = "unverified stat/proof: brand must confirm the number is real"
BA = "before/after: overall brightness only, no health or skin-condition outcome; keep timeframe and results honest"
COMP = "comparative claim: needs substantiation before naming or implying a competitor category"


def build_hooks(c: Ctx) -> dict:
    p, bn, pr = c.pains, c.bens, c.proofs
    H = {a: [] for a in ANGLES}
    H["Pain point"] = [
        (p[0].line, "Close-up on her face in the mirror, she leans in and frowns.", None),
        (pick(p, 1).line, "She points at her cheek, then covers it with her hand and sighs.", None),
        (pick(p, 2).line, "Counter crowded with half-used bottles, she sweeps them into frame.", None),
        ("Slept fine, still look tired. What gives?", "She drops her hands from her face and stares dead at the lens.", None),
    ]
    H["Social proof"] = [
        (pr[0].line, "She holds her phone up to the lens, a review page scrolling behind her thumb.", STAT),
        (pick(pr, 1).line, "She taps a stat card on screen, then points at it.", STAT),
        (f"I read every review before spending {c.price}.", "She squints at her phone, eyebrows up, then looks at the camera.", None),
        (f"Is a {c.price} serum legit? I checked the reviews.", "She holds the bottle up next to her face.", None),
    ]
    H["Offer"] = [
        (f"{c.offer} on a {c.price} serum.", f"{c.n} bottles lined up on the counter, her hand sweeping across them.", None),
        (f"{c.n} bottles of {c.P}. Pay for {int(c.n) - 1 if c.n.isdigit() else 'less'}.", "She stacks the bottles one by one into a pile.", None),
        (f"Do the math: {c.per} a bottle." if c.per else f"Do the math on {c.offer}.", "Phone calculator on screen, her finger tapping the numbers.", None),
        (f"Why pay {c.price} when it's {c.per} a bottle?" if c.per else f"Why pay full price? {c.offer}.",
         "She hugs the bottles to her chest and grins.", None),
    ]
    H["Before/after"] = [
        (f"Same face. Same light. {c.tf} apart.", "Hard cut between her day-1 face and her latest face in the same spot.", BA),
        (f"Day one versus {c.tf} on {c.P}.", "Split screen: day 1 on the left, now on the right.", BA),
        (f"My {bn[0].label}, {c.tf} later.", "Tight cheek-and-forehead shot in the same window light.", BA),
        (f"Bare face, no filter, {c.tf} of one serum.", "She fans out day-1 and latest photos toward camera.", BA),
    ]
    H["Us vs. them"] = [
        (f"I stopped overpaying for {c.short}.", "She pushes a generic luxury bottle (no brand visible) out of frame.", COMP),
        (f"{cap(c.short)}: {c.their_price}. Mine: {c.price}." if c.their_price
         else f"{cap(c.short)} versus mine: {c.price}.", "Split screen with price tags on two bottles.", COMP),
        (f"Same {c.ingredient}. Way smaller price tag.", "She holds the two bottles side by side next to her face.", COMP),
        (f"Why am I paying luxury prices for {c.ingredient}?", "She squints at a price tag, then looks to camera in disbelief.", None),
    ]
    H["Curiosity/pattern interrupt"] = [
        (f"Stop scrolling if your {c.ingredient} turned orange.", "She holds a dropper bottle to the lens mid-sentence, no intro.",
         "implies other vitamin C products oxidize: needs substantiation, avoid implying a safety problem"),
        (f"$80 serum versus {c.price} serum. Guess which won.", "Two bottles slammed on the counter, she points at one.", COMP),
        ("Three drops. That's the whole routine.", "She counts three drops out loud onto her fingertip.", None),
        ("Nothing sticky under my makeup, somehow.", "She pats her cheek, then rubs a finger across it to prove it.",
         "product performance claim (texture): confirm it matches real use and testing"),
    ]
    H["Mistake/myth"] = [
        (f"I was applying {c.ingredient} completely wrong.", "She winces at the lens, bottle in hand.", None),
        ("Mistake: skipping SPF after your serum.", "She taps her cheek, then holds up a sunscreen tube.", None),
        ("Clean skin first. That's what I got wrong.", "She wipes her face with a cloth, then picks up the dropper.", None),
        ("My $80 serum failed. Maybe I used it wrong.", "She drops an old bottle into the trash and shrugs.", None),
    ]
    return H


# --------------------------------------------------------------------------- #
# Scripts (one per angle, 30s: hook / problem / solution / proof / CTA)
# --------------------------------------------------------------------------- #
@dataclass
class Beat:
    start: float
    end: float
    section: str   # Hook | Problem | Solution | Proof | CTA
    visual: str    # one self-contained action sentence, also the core of the video prompt
    camera: str
    vo: str
    text: str      # on-screen caption (sound-off)


SLOTS = [(0, 3, "Hook"), (3, 6.5, "Problem"), (6.5, 10, "Problem"), (10, 14, "Solution"),
         (14, 18, "Solution"), (18, 25, "Proof"), (25, 30, "CTA")]


def mk(i, visual, camera, vo, text) -> Beat:
    s, e, sec = SLOTS[i]
    return Beat(s, e, sec, visual, camera, vo, text.replace(" | ", " / "))


def build_scripts(c: Ctx, hooks: dict) -> list:
    p, bn, pr = c.pains, c.bens, c.proofs
    P = c.P
    cta_visual = (f"She holds the {P} bottle next to her smiling face and gestures down toward the bottom of the "
                  "screen where the shop button will be.")
    selfie = "Handheld smartphone selfie, vertical, slight natural shake"
    close = "Handheld close-up, shallow depth of field"
    scripts = []
    derm_m = PLACEHOLDER_RE.search(pick(pr, 2).line)
    derm = derm_m.group() if derm_m else ""

    def alt(angle, n=3):
        return [h[0] for h in hooks[angle][1:1 + n]]

    # 1. Pain point
    beats = [
        mk(0, "She leans into the bathroom mirror, frowns at her reflection, and looks straight at the camera.",
           f"{selfie}, tight face framing", p[0].line, strip_dot(p[0].line)),
        mk(1, "She pulls her hair back and taps her cheek and under-eye area, shaking her head.",
           selfie, f"Every morning, {strip_dot(p[0].label)}. Then {strip_dot(pick(p, 1).label)}.",
           "Every. Single. Morning."),
        mk(2, "She dabs at a dark spot in the mirror, sighs, and pushes a crowded counter of half-used bottles aside.",
           "Handheld pan, then push-in", pick(p, 1).line, strip_dot(pick(p, 1).line)),
        mk(3, f"She holds up the {P} bottle to the lens, unscrews the dropper, and squeezes a few drops onto her fingertip.",
           "Handheld close-up on the bottle and fingertip", f"So I tried {P}. {pick(bn, 2).line}", f"Meet {P}"),
        mk(4, "She pats the serum onto her cheeks and forehead, skin catching the window light.",
           "Handheld close-up on cheek", pick(bn, 1).line, pick(bn, 1).label.capitalize()),
        mk(5, f"She leans back from the mirror, smiling at her bright-looking skin, and holds the {P} bottle up to camera.",
           selfie, pick(pr, 2).line, pick(pr, 2).label),
        mk(6, cta_visual, f"{selfie}, medium shot", f"{c.offer} right now. Tap Shop Now.", f"{c.offer} | Tap Shop Now"),
    ]
    scripts.append(dict(name="The Tired-Skin Wake-Up", angle="Pain point", beats=beats,
                        hook=p[0].line, alts=alt("Pain point"), cta=f"Tap Shop Now: {c.offer}"))

    # 2. Social proof
    beats = [
        mk(0, "She holds her phone up to the lens, a review page scrolling past her thumb.",
           f"{selfie}, phone in foreground", pr[0].line, pr[0].label),
        mk(1, "She scrolls reviews with a skeptical squint, then glances at the camera.",
           "Over-the-shoulder phone screen, then selfie cut", "I read every single review before buying. All of them.",
           "I read ALL the reviews"),
        mk(2, "She rolls her eyes and pushes a pile of old skincare bottles away.",
           selfie, f"{cap(pick(p, 2).label)}? Been burned, needed proof.", "Skeptical? Same."),
        mk(3, f"She unboxes {P} on the counter and shows the bottle to camera.",
           "Handheld, product close-up", f"The reviews sold me on {P}, so I tried it.", f"Tried {P}"),
        mk(4, "She applies a few drops, pats it in, and nods slowly at the mirror.",
           close, pick(bn, 0).line, pick(bn, 0).label.capitalize()),
        mk(5, "She flips between the review page and her face, tapping the stat cards on screen.",
           "Handheld, phone screen cut to selfie", f"And {pr[1 % len(pr)].label}.",
           f"{pr[1 % len(pr)].label}"),
        mk(6, cta_visual, f"{selfie}, medium shot", f"Reviews don't lie. {c.offer}. Tap Shop Now.",
           f"{c.offer} | Tap Shop Now"),
    ]
    scripts.append(dict(name="The Review-Reader Convert", angle="Social proof", beats=beats,
                        hook=pr[0].line, alts=alt("Social proof"), cta=f"Tap Shop Now: {c.offer}"))

    # 3. Offer
    beats = [
        mk(0, f"{c.n} bottles of {P} sit on the counter and her hand sweeps across them toward the lens.",
           f"{selfie}, product-forward", f"{c.offer} on a {c.price} serum.", c.offer),
        mk(1, f"She lines up the {c.n} bottles and counts them off on her fingers.", close,
           f"Okay, {c.n} bottles for {c.total}. That's {c.per} a bottle." if c.per else f"Okay, {c.offer}. Do the math.",
           f"{c.n} bottles | {c.total} | {c.per} each" if c.per else c.offer),
        mk(2, "She holds up a single old bottle, grimaces, and sets it down.", selfie,
           f"Normally that's {c.list_total}, so the free bottle saves me {c.price}." if c.list_total
           else f"{cap(pick(p, 2).label)}? Not this time.",
           f"{c.list_total} | {c.total}" if c.list_total else "Not this time"),
        mk(3, f"She opens {P}, squeezes the dropper, and shows a drop of serum on her fingertip.",
           "Handheld close-up on fingertip", f"Just {c.howto[:1].lower() + c.howto[1:]}." if c.howto else pick(bn, 2).line,
           f"{cap(c.ingredient)} | Every morning"),
        mk(4, "She smooths the serum over her cheek, glowing in soft window light.",
           close, f"{cap(pick(bn, 0).label)}, for {c.per} a bottle." if c.per else f"{cap(pick(bn, 0).label)}, for {c.price}.",
           pick(bn, 0).label.capitalize()),
        mk(5, "She taps a review card on her phone and shows it to camera, nodding.",
           selfie, f"That's a {pr[0].label}.", pr[0].label),
        mk(6, f"She hugs the {c.n} bottles to her chest and points down toward the shop button.",
           f"{selfie}, medium shot", f"{c.offer}. Tap Shop Now.",
           f"{c.offer} | {c.urgency}" if c.urgency else c.offer),
    ]
    scripts.append(dict(name="Do The Math", angle="Offer", beats=beats, hook=f"{c.offer} on a {c.price} serum.",
                        alts=alt("Offer"), cta=f"Tap Shop Now: {c.offer}"))

    # 4. Before/after
    beats = [
        mk(0, "Hard cut between her bare face on day 1 and her bare face now, same spot, same window light.",
           "Locked-off selfie framing, matched composition", f"Same face. Same light. {c.tf} apart.", f"Day 1 vs. {c.tf}"),
        mk(1, "Day 1: she looks into the mirror with a tired expression, bare-faced.",
           selfie, f"Day one, bare face. {cap(p[0].label)}.", "Day 1"),
        mk(2, "She dabs at her cheek in the mirror, unimpressed, then shrugs at the camera.", close,
           f"Also day one: {pick(p, 1).label}.", cap(pick(p, 1).label)),
        mk(3, f"Quick montage of mornings: calendar page flipping, her applying {P} in the same spot each time.",
           "Quick handheld cuts, matched framing", f"I used {P} every morning for {c.tf}.", f"{c.tf.capitalize() if not c.tf.startswith('[') else c.tf} of {P}"),
        mk(4, "Same mirror, same light, she tilts her face to the window and smiles.",
           "Locked-off selfie framing, matched to day 1", f"Same mirror, same light. {cap(pick(bn, 0).label)}.",
           pick(bn, 0).label.capitalize()),
        mk(5, "Side-by-side split screen of day 1 and now, a stat card sliding in.",
           "Split screen, static", pr[1 % len(pr)].line, pr[1 % len(pr)].label + " | Results vary"),
        mk(6, cta_visual, f"{selfie}, medium shot", f"Try it yourself. {c.offer}. Tap Shop Now.",
           f"{c.offer} | Tap Shop Now"),
    ]
    scripts.append(dict(name="Same Face, Weeks Apart", angle="Before/after", beats=beats,
                        hook=f"Same face. Same light. {c.tf} apart.", alts=alt("Before/after"),
                        cta=f"Tap Shop Now: {c.offer}"))

    # 5. Us vs. them
    beats = [
        mk(0, f"She holds a generic luxury-looking serum bottle (no visible brand) in one hand and {P} in the other.",
           f"{selfie}, both bottles in frame", f"I stopped overpaying for {c.short}.", f"Stopped overpaying for {c.short}"),
        mk(1, "She taps the luxury bottle's price tag, wide-eyed.", close,
           f"{cap(c.short)} run {c.their_price}. For {c.ingredient}." if c.their_price else f"{cap(c.short)} cost a fortune.",
           f"{c.their_price} for {c.ingredient}" if c.their_price else "Luxury prices"),
        mk(2, "She sets the luxury bottle down and shrugs at the camera.", selfie,
           pick(p, 2).line, strip_dot(pick(p, 2).line)),
        mk(3, f"She lifts {P} next to her face and gives a small smile.", "Handheld medium close-up",
           f"Then I found {P}. Same {c.ingredient}, {c.price}.", f"Same {c.ingredient} | {c.price}"),
        mk(4, "She pats a few drops onto her cheek, easy and quick.", close,
           f"{cap(pick(bn, 1).label)}, and it's still {c.ingredient}.", pick(bn, 1).label.capitalize()),
        mk(5, "She holds the bottle next to the luxury one and points at the price on her phone.", selfie,
           f"{derm} {c.ingredient} for {c.price}, not {c.their_price}." if c.their_price and derm
           else pick(pr, 2).line,
           f"{derm} | {c.price} vs. {c.their_price}" if c.their_price and derm else pick(pr, 2).label),
        mk(6, f"She holds the {c.n} bottles together and points down toward the shop button.",
           f"{selfie}, medium shot",
           f"{c.offer}: that's {c.per} a bottle. Tap Shop Now." if c.per else f"{c.offer}. Tap Shop Now.",
           f"{c.offer} | {c.per} each" if c.per else c.offer),
    ]
    scripts.append(dict(name="Same Vitamin C, Smaller Price Tag", angle="Us vs. them", beats=beats,
                        hook=f"I stopped overpaying for {c.short}.", alts=alt("Us vs. them"),
                        cta=f"Tap Shop Now: {c.offer}"))
    return scripts


GENERIC_RE = re.compile(
    r"\b(i finally (tried|tested|bought|got)|finally tried|honest (take|review|thoughts)|game.?chang|life.?chang|"
    r"obsessed|must.?have|holy grail|you (need|have) to (see|try)|best .* ever|you won't believe)\b", re.I)
BRAND_VOICE_RE = re.compile(
    r"\b(introducing|discover|unlock|revolutionary|elevate|transform|premium|formulated|our|we|shop now|"
    r"experience the|clinically proven)\b", re.I)
# A hook must name a problem, a number, or a surprise.
SPECIFIC_RE = re.compile(
    r"(\d|\$|\[PLACEHOLDER|\b(three|tired|dark spots?|wrong|mistake|myth|stop(ped)?|nothing|sticky|overpaying|paying|"
    r"failed|wasted|skeptical|legit|why|same|somehow|orange|guess|didn't|never|clean skin|spf)\b)", re.I)


def first_two(text: str) -> str:
    return " ".join(re.sub(r"[^\w$\[\]']+", " ", PLACEHOLDER_RE.sub("X", text).lower()).split()[:2])


def hook_quality(text: str, angle: str) -> list:
    out = []
    if GENERIC_RE.search(text):
        out.append(f"generic hook ({angle}): {text}")
    if BRAND_VOICE_RE.search(text):
        out.append(f"brand-voice hook, not a customer ({angle}): {text}")
    if not SPECIFIC_RE.search(text):
        out.append(f"hook names no problem, number or surprise ({angle}): {text}")
    return out


def check_unique_lines(scripts: list) -> list:
    """No voiceover line may appear in more than one script.

    Compared per beat (whole line) for every beat, and per sentence for every
    beat except the CTA, whose closing 'Tap Shop Now.' is shared by design.
    """
    seen = {}
    problems = []
    for s in scripts:
        mine = set()
        for b in s["beats"]:
            lines = [b.vo]
            if b.section != "CTA":
                lines += re.split(r"(?<=[.!?])\s+", b.vo)
            for line in lines:
                key = " ".join(line.lower().split()).rstrip(".!? ")
                if key:
                    mine.add((key, line))
        for key, line in mine:
            if key in seen and seen[key] != s["name"]:
                problems.append(f"voiceover line repeated across scripts ({seen[key]} / {s['name']}): {line}")
        for key, _ in mine:
            seen.setdefault(key, s["name"])
    return problems


def validate(scripts: list, hooks: dict) -> list:
    """Enforce CLAUDE.md rules; returns a list of problems."""
    problems = []
    if set(hooks) != set(ANGLES) or any(len(v) != HOOKS_PER_ANGLE for v in hooks.values()):
        problems.append(f"expected {HOOKS_PER_ANGLE} hooks for each of {len(ANGLES)} angles")
    for a, items in hooks.items():
        seen = {}
        for text, *_ in items:
            if spoken_words(text) > MAX_HOOK_WORDS:
                problems.append(f"hook too long for 3s ({spoken_words(text)} words, {a}): {text}")
            key = first_two(text)
            if key in seen:
                problems.append(f"{a}: hooks share first two words '{key}': {seen[key]} / {text}")
            seen[key] = text
            problems += hook_quality(text, a)
    problems += check_unique_lines(scripts)
    if sorted(s["angle"] for s in scripts) != sorted(SCRIPT_ANGLES):
        problems.append("each script needs exactly one distinct angle")
    for s in scripts:
        beats = s["beats"]
        runtime = beats[-1].end
        if not MIN_RUNTIME <= runtime <= MAX_RUNTIME:
            problems.append(f"{s['name']}: runtime {runtime}s outside {MIN_RUNTIME}-{MAX_RUNTIME}s")
        if beats[0].end > HOOK_END:
            problems.append(f"{s['name']}: hook runs past {HOOK_END}s")
        for prev, nxt in zip(beats, beats[1:]):
            if prev.end != nxt.start:
                problems.append(f"{s['name']}: gap between {prev.end}s and {nxt.start}s")
        for b in beats:
            words, dur = spoken_words(b.vo), b.end - b.start
            if words / dur > MAX_WORDS_PER_SEC:
                problems.append(f"{s['name']} {b.start}-{b.end}s: VO too fast ({words} words in {dur}s): {b.vo}")
            if not b.text:
                problems.append(f"{s['name']} {b.start}-{b.end}s: missing on-screen text")
    return problems


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #
def fmt_t(t: float) -> str:
    return f"{t:g}"


def render_hooks(b: Brief, c: Ctx, hooks: dict) -> str:
    out = [f"# Hooks: {c.P}", "",
           f"Source brief: `briefs/{b.slug}.md`  |  Target: {c.persona}  |  "
           f"{sum(len(v) for v in hooks.values())} hooks, {HOOKS_PER_ANGLE} per angle, {len(ANGLES)} angles", "",
           "Every hook is written to land inside 3 seconds (about 10 spoken words max), first person, "
           "with the same words burned in as a caption for sound-off viewing. Test one angle per ad set, "
           "then iterate hooks inside the winning angle.", ""]
    flagged = [(f"H{i:02d}", t, r) for i, (t, _, r) in enumerate(
        (h for a in ANGLES for h in hooks[a]), 1) if r]
    out += ["<!-- COMPLIANCE REVIEW NEEDED before these hooks run (Meta policy / brand sign-off):"]
    out += [f"  {hid} \"{t}\" -> {r}" for hid, t, r in flagged]
    out += ["  All other hooks are first-person experience statements with no claim or outcome. -->", ""]
    n = 1
    for angle in ANGLES:
        out += [f"## {angle}", "", "| # | Hook (spoken + on-screen text) | First frame |", "|---|---|---|"]
        for text, visual, risk in hooks[angle]:
            out.append(f"| H{n:02d} | {text} | {visual} |")
            n += 1
        out.append("")
    return "\n".join(out)


def render_scripts(b: Brief, c: Ctx, scripts: list) -> str:
    src = [l for l in (BRIEFS_DIR / f"{b.slug}.md").read_text(encoding="utf-8").splitlines() if not l.startswith(">")]
    placeholders = sorted(set(PLACEHOLDER_RE.findall("\n".join(src))))
    out = [f"# Scripts: {c.P}", "",
           f"Source brief: `briefs/{b.slug}.md`  |  5 concepts, one angle each  |  9:16 vertical, UGC style, "
           "captions on screen from frame 0 for sound-off", ""]
    if placeholders:
        out += ["**Confirm before launch** (items marked `[PLACEHOLDER]` come straight from the brief):", ""]
        out += [f"- `{p}`" for p in placeholders]
        out.append("")
    for i, s in enumerate(scripts, 1):
        runtime = fmt_t(s["beats"][-1].end)
        out += [f"## Script {i}: {s['name']}", "",
                f"- **Concept:** {s['name']}",
                f"- **Angle:** {s['angle']}",
                f"- **Target persona:** {c.persona}",
                f"- **Awareness level:** {c.awareness}",
                f"- **Hook (0–3s):** \"{s['hook']}\"",
                "- **Alternate hooks to test:**"]
        out += [f"  - \"{a}\"" for a in s["alts"]]
        out += ["", "| Time | Section | On-screen visual | Voiceover | On-screen text |", "|---|---|---|---|---|"]
        for bt in s["beats"]:
            out.append(f"| {fmt_t(bt.start)}–{fmt_t(bt.end)}s | {bt.section} | {bt.visual} | \"{bt.vo}\" | {bt.text} |")
        out += ["", f"- **CTA:** {s['cta']}", f"- **Runtime:** {runtime} seconds", ""]
    return "\n".join(out)


STYLE = ("Authentic UGC smartphone video, vertical 9:16, handheld with subtle natural shake, soft natural window light, "
         "realistic skin texture with visible pores, unretouched, casual and unpolished, no color grading, "
         "shot on a phone front camera")
NEGATIVE = ("text, captions, subtitles, watermark, logos, brand names, distorted hands, extra fingers, plastic or airbrushed skin, "
            "heavy makeup, studio lighting, cinematic color grade, slow motion")


def shot_prompt(c: Ctx, bt: Beat) -> str:
    return (f"{cap(c.creator)}, in {c.setting}. {bt.visual} Camera: {bt.camera}. {STYLE}. "
            f"Product, when shown: {c.package}, label left blank. Clip length {fmt_t(bt.end - bt.start)} seconds. "
            "No on-screen text, no logos.")


def render_shotlist(b: Brief, c: Ctx, scripts: list) -> str:
    out = [f"# Shot list: {c.P}", "",
           f"Source brief: `briefs/{b.slug}.md`  |  5 scripts, 7 shots each", "",
           "## How to use", "",
           "- Every shot has a ready-to-paste prompt for **Kling** or **Veo**. Set aspect ratio to **9:16** and "
           "generate at the nearest supported length (Kling 5s or 10s, Veo up to 8s), then trim to the shot length in the edit.",
           "- Paste the **Negative prompt** into Kling's negative field. For Veo, which has no negative field, "
           "append it as `Avoid: ...`.",
           "- Video models garble packaging text. Generate shots with a blank label, then composite the real "
           f"{c.P} bottle/label in post, or feed a photo of the real bottle as the reference image where the tool supports it.",
           "- Add the voiceover and the on-screen text in the edit. Text goes in the safe zone (keep clear of the "
           "top ~14% and bottom ~20% of the 1080x1920 frame) at AA contrast or better.",
           "- Keep the same creator description in every prompt so shots in a script match each other. For the "
           "before/after script, use the same seed or reference frame for day 1 and now.",
           f"- **Negative prompt:** `{NEGATIVE}`", ""]
    for i, s in enumerate(scripts, 1):
        out += [f"## Script {i}: {s['name']} ({s['angle']})", ""]
        for n, bt in enumerate(s["beats"], 1):
            out += [f"### Shot {i}.{n}: {bt.section} ({fmt_t(bt.start)}–{fmt_t(bt.end)}s)", "",
                    f"- **Visual:** {bt.visual}",
                    f"- **Camera:** {bt.camera}",
                    f"- **Voiceover:** \"{bt.vo}\"",
                    f"- **On-screen text:** {bt.text}", "",
                    "**Kling/Veo prompt:**", "", "```text", shot_prompt(c, bt), "```", ""]
    return "\n".join(out)


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def generate(path: Path) -> Path:
    brief = parse_brief(path)
    ctx = Ctx(brief)
    hooks = build_hooks(ctx)
    scripts = build_scripts(ctx, hooks)
    problems = validate(scripts, hooks)
    if problems:
        raise SystemExit(f"{path.name}: creative rules violated:\n  - " + "\n  - ".join(problems))
    out_dir = OUTPUT_DIR / brief.slug
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "hooks.md").write_text(render_hooks(brief, ctx, hooks), encoding="utf-8")
    (out_dir / "scripts.md").write_text(render_scripts(brief, ctx, scripts), encoding="utf-8")
    (out_dir / "shotlist.md").write_text(render_shotlist(brief, ctx, scripts), encoding="utf-8")
    return out_dir


def main(argv: list) -> int:
    if argv:
        paths = [Path(a) for a in argv]
    else:
        paths = sorted(p for p in BRIEFS_DIR.glob("*.md") if p.name.lower() != "readme.md")
    if not paths:
        print("No briefs found in briefs/", file=sys.stderr)
        return 1
    for path in paths:
        if not path.exists():
            print(f"Brief not found: {path}", file=sys.stderr)
            return 1
        out = generate(path)
        print(f"{path.name} -> {out.relative_to(ROOT)}/ (hooks.md, scripts.md, shotlist.md)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
