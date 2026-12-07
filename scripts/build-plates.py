"""Builds the octynhq org-profile plates (Paper register, octyn.co brand system).
Type is set with HarfBuzz and outlined to paths, so GitHub renders it exactly
without loading fonts.

Rebuild: put Archivo[wdth,wght].ttf and ChivoMono[wght].ttf (google/fonts, ofl/)
in scripts/fonts/ as Archivo.ttf and ChivoMono.ttf, pip install uharfbuzz fonttools,
then: python scripts/build-plates.py profile
"""
import sys, os
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

OUT = sys.argv[1]
FD = os.path.join(os.path.dirname(__file__), "fonts")

# Paper tokens (Agency docs/rebrand/DESIGN.md §1)
BG, SURF, INK, BODY, MUTE, LINE = "#E8E3D9", "#EFEBE3", "#28251F", "#3F3B34", "#655F55", "#BDB6A8"
RED = "#c8402a"
ink = lambda a: f"rgba(40,37,31,{a})"

# Mark geometry (octyn-site components/ground/geometry.ts), 11x11 units. Never redrawn.
FRAME_A = "M9 7.7L9 2L0 2L0 11L9 11L9 9.3L8 9.3L8 10L1 10L1 3L8 3L8 7.7Z"
FRAME_B = "M2 3.3L2 9L11 9L11 0L2 0L2 1.7L3 1.7L3 1L10 1L10 8L3 8L3 3.3Z"
PINS = "M6 0.98h1v1.04h-1Z M4 8.98h1v1.04h-1Z"

_faces = {}
def font(name, **axes):
    key = (name, tuple(sorted(axes.items())))
    if key not in _faces:
        blob = hb.Blob.from_file_path(os.path.join(FD, name))
        f = hb.Font(hb.Face(blob))
        if axes:
            f.set_variations(axes)
        _faces[key] = f
    return _faces[key]

ARCH = lambda w, wd=100: font("Archivo.ttf", wght=w, wdth=wd)
MONO = lambda w=400: font("ChivoMono.ttf", wght=w)

def text(s, x, y, size, f, fill=INK, anchor="start", track=0.0):
    """Shape `s` and return (svg path element, advance width in px)."""
    upem = f.face.upem
    buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties()
    hb.shape(f, buf, {"kern": True, "liga": True})
    sc = size / upem
    total = sum(p.x_advance for p in buf.glyph_positions) * sc + track * size * max(len(s) - 1, 0)
    ox = x - (total if anchor == "end" else total / 2 if anchor == "middle" else 0)
    pen = SVGPathPen(None, ntos=lambda v: ("%.1f" % v).rstrip("0").rstrip("."))
    cx = 0.0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        t = TransformPen(pen, (sc, 0, 0, -sc, ox + cx + pos.x_offset * sc, y - pos.y_offset * sc))
        f.draw_glyph_with_pen(info.codepoint, t)
        cx += pos.x_advance * sc + track * size
    d = pen.getCommands()
    return f'<path fill="{fill}" d="{d}"/>', total

def width(s, size, f, track=0.0):
    return text(s, 0, 0, size, f, track=track)[1]

def defs():
    return f"""<defs>
  <filter id="grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/>
    <feColorMatrix values="0 0 0 0 0.16  0 0 0 0 0.145  0 0 0 0 0.12  0 0 0 .55 0"/>
  </filter>
  <pattern id="hatch" patternUnits="userSpaceOnUse" width="0.34" height="0.34" patternTransform="rotate(45)">
    <rect width="0.34" height="0.34" fill="{SURF}"/>
    <path d="M0 0V0.34" stroke="{INK}" stroke-opacity=".22" stroke-width="0.045"/>
  </pattern>
</defs>"""

def ground(W, H):
    return f'<rect width="{W}" height="{H}" fill="{BG}"/><rect width="{W}" height="{H}" filter="url(#grain)" opacity=".06"/>'

def sheet_frame(x, y, w, h):
    """Hairline frame with registration marks just outside each corner (§5)."""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{ink(.16)}"/>']
    for cx, cy in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)):
        sx = -1 if cx == x else 1
        sy = -1 if cy == y else 1
        out.append(f'<path d="M{cx + sx*6} {cy}h{sx*12}M{cx} {cy + sy*6}v{sy*12}" stroke="{INK}" stroke-width="1"/>')
    return "".join(out)

def brackets(x, y, w, h, color, arm=10, sw=1.5, inset=0):
    x0, y0, x1, y1 = x + inset, y + inset, x + w - inset, y + h - inset
    d = (f"M{x0} {y0+arm}V{y0}H{x0+arm}M{x1-arm} {y0}H{x1}V{y0+arm}"
         f"M{x1} {y1-arm}V{y1}H{x1-arm}M{x0+arm} {y1}H{x0}V{y1-arm}")
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"/>'

def mark(x, y, s, plate=True):
    """The interlock at scale s (px per unit). plate=True draws the hatched line plate."""
    sw = 1.4 / s
    if plate:
        return (f'<g transform="translate({x} {y}) scale({s})">'
                f'<path d="{FRAME_A}" fill="url(#hatch)"/><path d="{FRAME_A}" fill="none" stroke="{INK}" stroke-width="{sw}"/>'
                f'<path d="{FRAME_B}" fill="url(#hatch)"/><path d="{FRAME_B}" fill="none" stroke="{INK}" stroke-width="{sw}"/>'
                f'<path d="{PINS}" fill="{INK}"/></g>')
    return f'<g transform="translate({x} {y}) scale({s})"><path d="{FRAME_A} {FRAME_B} {PINS}" fill="{INK}"/></g>'

def svg(W, H, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="{label}">{defs()}{ground(W, H)}{body}</svg>\n')

def write(name, s):
    with open(os.path.join(OUT, name), "w") as fh:
        fh.write(s)
    print(f"{name}: {len(s)//1024} KB")

# ── Plate 1: the head ─────────────────────────────────────────────────────────
def hero():
    W, H = 1280, 520
    b = [sheet_frame(40, 40, W - 80, H - 80)]
    # mono breadcrumb and sheet name, sentence case
    b.append(text("OCTYN / GitHub", 76, 86, 15, MONO(400), MUTE)[0])
    b.append(text("Sheet 0 · the firm", W - 76, 86, 14, MONO(400), MUTE, anchor="end")[0])
    # headline pair: heavy wide over light, red full stop ends the claim
    hs = 820 / width("Intelligent systems,", 100, ARCH(780, 112), -0.025) * 100
    p, _ = text("Intelligent systems,", 72, 150 + hs, hs, ARCH(780, 112), INK, track=-0.025)
    b.append(p)
    p, w2 = text("built and run", 72, 150 + hs * 2.02, hs, ARCH(250, 108), INK, track=-0.025)
    b.append(p)
    b.append(text(".", 72 + w2 + hs * 0.02, 150 + hs * 2.02, hs, ARCH(780, 112), RED)[0])
    print("hero size", round(hs, 1))
    # one plain sentence
    b.append(text("Each system is built for one company, then run and kept current by OCTYN.", 76, 392, 19, ARCH(400, 100), BODY)[0])
    b.append(text("Operations · Growth · Product", 76, 436, 15, MONO(400), MUTE)[0])
    # the hatched mark band on the right, in red corner brackets (second and last red)
    s, mx, my = 21, 948, 136
    b.append(mark(mx, my, s))
    b.append(brackets(mx - 28, my - 28, 11 * s + 56, 11 * s + 56, RED))
    b.append(text("Fig. 1 · Two frames and two pins. One system, and we stay to run it.", W - 76, H - 60, 13.5, MONO(400), MUTE, anchor="end")[0])
    write("hero.svg", svg(W, H, "".join(b), "OCTYN. Intelligent systems, built and run. Each system is built for one company, then run and kept current by OCTYN."))

# ── Plate 2: three systems, drawn (octyn-site lobby/family-drawings.ts) ───────
C, BW, BH = 180, 176, 32
BX = C - BW / 2
def box(y, label): return ("box", BX, y, BW, BH, label)
def v(y0, y1): return ("line", f"M{C} {y0}V{y1}", False)

DRAW = {
 "operations": (440, [
   ("tab", 34, 6, 84, 24, "requests"), ("tab", 138, 6, 84, 24, "orders"), ("tab", 242, 6, 84, 24, "documents"),
   ("line", f"M76 30C76 50 {C} 44 {C} 64", False), ("line", f"M{C} 30V64", False), ("line", f"M284 30C284 50 {C} 44 {C} 64", False),
   box(64, "capture"), v(96, 128), box(128, "route and act"), v(160, 190),
   ("mark", C, 204, "a person signs off", C + 24, 208), v(218, 246),
   box(246, "follow through"), v(278, 308), ("store", BX, 308, BW, BH, "one record"), v(340, 370),
   box(370, "visibility"), ("line", f"M{BX} 424H{BX+BW}", True), ("note", BX + BW + 8, 428, "baseline", "start")]),
 "growth": (420, [
   box(6, "find"), v(38, 70), box(70, "understand"),
   ("line", f"M{C} 102C{C} 118 45 114 45 134", False), ("line", f"M{C} 102C{C} 118 127 114 127 134", False),
   ("line", f"M{C} 102C{C} 118 209 114 209 134", False), ("line", f"M{C} 102C{C} 118 291 114 291 134", False),
   ("tab", 8, 134, 74, 24, "outreach"), ("tab", 90, 134, 74, 24, "content"), ("tab", 172, 134, 74, 24, "search"), ("tab", 254, 134, 74, 24, "inbound"),
   ("line", f"M45 158C45 180 {C} 172 {C} 192", False), ("line", f"M127 158C127 176 {C} 176 {C} 192", False),
   ("line", f"M209 158C209 176 {C} 176 {C} 192", False), ("line", f"M291 158C291 180 {C} 172 {C} 192", False),
   ("mark", C, 206, "a person approves", C + 24, 210), v(220, 248), box(248, "follow through"), v(280, 310),
   ("store", BX, 310, BW, BH, "record and learn"),
   ("line", f"M{BX+BW} 326H348V22H{BX+BW}", True), ("note", 340, 372, "what worked feeds the next find", "end")]),
 "product": (380, [
   ("tab", 34, 6, 84, 24, "voice"), ("tab", 138, 6, 84, 24, "text"), ("tab", 242, 6, 84, 24, "events"),
   ("line", f"M76 30C76 50 {C} 44 {C} 64", False), ("line", f"M{C} 30V64", False), ("line", f"M284 30C284 50 {C} 44 {C} 64", False),
   box(64, "understand"), v(96, 136),
   ("bound", BX - 14, 120, BW + 28, 76, "limits the product team sets"),
   box(136, "decide and act"), ("store", 8, 136, 64, BH, "memory"), ("line", f"M72 152H{BX}", False),
   ("mark", BX + BW + 14, 120, "", 0, 0), v(196, 224), box(224, "return · API"), v(256, 284), box(284, "kept current"),
   ("line", f"M{BX+BW} 300H350V80H{BX+BW}", True), ("note", 342, 340, "re-set as models move", "end")]),
}

def part(p):
    k = p[0]
    m = MONO(400)
    if k in ("box", "tab", "store"):
        _, x, y, w, h, label = p
        stroke = ink(.5) if k == "tab" else INK
        fillc = MUTE if k == "tab" else INK
        o = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{BG}" stroke="{stroke}"/>'
        if k == "store":
            o += f'<path d="M{x} {y+6}H{x+w}" stroke="{INK}"/>'
        return o + text(label, x + w / 2, y + h / 2 + 4.5 + (2 if k == "store" else 0), 13.5, m, fillc, "middle", -0.02)[0]
    if k == "bound":
        _, x, y, w, h, label = p
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{ink(.42)}" stroke-dasharray="6 4"/>'
                + text(label, x + w / 2, y + h - 7, 11.5, m, MUTE, "middle", -0.02)[0])
    if k == "mark":
        _, cx, cy, label, lx, ly = p
        o = (f'<circle cx="{cx}" cy="{cy}" r="14" fill="{BG}" stroke="{INK}" stroke-width="1.25"/>'
             + mark(cx - 8, cy - 8, 16 / 11, plate=False))
        if label:
            o += text(label, lx, ly, 13, m, INK, track=-0.02)[0]
        return o
    if k == "line":
        _, d, chain = p
        if chain:
            return f'<path d="{d}" fill="none" stroke="{ink(.42)}" stroke-dasharray="22 4 3 4"/>'
        return f'<path d="{d}" fill="none" stroke="{ink(.62)}"/>'
    if k == "note":
        _, x, y, t, anchor = p
        return text(t, x, y, 12.5, m, MUTE, anchor, -0.02)[0]

def ordered(parts):
    # lines first so boxes sit on top of them
    return sorted(parts, key=lambda p: 0 if p[0] == "line" else 1)

FAM = [
  ("operations", "Operations systems", "Your operations were built for", "an earlier way of working.", "The same team carries more of the operation."),
  ("growth", "Growth systems", "You are growing faster", "than you can hire.", "Growth stops waiting on the next hire."),
  ("product", "Product systems", "Your product needs", "AI inside it.", "Models are upgraded as better ones ship."),
]

def systems():
    W, H = 1280, 900
    b = [sheet_frame(40, 40, W - 80, H - 80)]
    b.append(text("OCTYN / Systems", 76, 86, 15, MONO(400), MUTE)[0])
    b.append(text("Sheet A · three systems", W - 76, 86, 14, MONO(400), MUTE, anchor="end")[0])
    p, w1 = text("Three kinds of system", 72, 168, 52, ARCH(780, 112), INK, track=-0.02)
    b.append(p)
    b.append(text(".", 72 + w1 - 1, 168, 52, ARCH(780, 112), RED)[0])
    b.append(text("Each one is drawn for one company, built, then run by us.", 72, 218, 34, ARCH(250, 108), INK, track=-0.02)[0])
    colw, gap = 360, 36
    x0 = (W - (3 * colw + 2 * gap)) / 2
    top = 290
    for i, (slug, name, s1, s2, changes) in enumerate(FAM):
        x = x0 + i * (colw + gap)
        b.append(f'<path d="M{x} {top}H{x+colw}" stroke="{ink(.16)}"/>')
        b.append(text(f"A{i+1} · {name}", x, top + 26, 14.5, MONO(500), INK)[0])
        b.append(text(s1, x, top + 62, 22.5, ARCH(640, 104), INK, track=-0.01)[0])
        b.append(text(s2, x, top + 90, 22.5, ARCH(300, 104), INK, track=-0.01)[0])
        h, parts = DRAW[slug]
        b.append(f'<g transform="translate({x} {top + 116}) scale(.92)">' + "".join(part(q) for q in ordered(parts)) + "</g>")
        b.append(text(changes, x, H - 74, 14, MONO(400), MUTE, track=-0.02)[0])
    write("systems.svg", svg(W, H, "".join(b), "Three kinds of system. Operations systems, for operations built for an earlier way of working. Growth systems, for companies growing faster than they can hire. Product systems, for products that need AI inside them. Each is drawn for one company, built, then run by OCTYN."))

# ── Plate 3: the close ────────────────────────────────────────────────────────
def close():
    W, H = 1280, 300
    b = [sheet_frame(40, 40, W - 80, H - 80)]
    b.append(mark(76, 80, 4.2, plate=False))
    b.append(text("OCTYN", 136, 118, 30, ARCH(780, 112), INK, track=0.02)[0])
    b.append(text("It starts with the Consult.", 76, 196, 28, ARCH(780, 110), INK, track=-0.015)[0])
    b.append(text("A map of your operation, and one fixed price in writing.", 76, 234, 26, ARCH(250, 106), INK, track=-0.015)[0])
    # primary action: red slab, on-red label, ink corner brackets
    bw, bh = 300, 64
    bx, by = W - 76 - bw, 160
    b.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="{RED}"/>')
    b.append(brackets(bx - 6, by - 6, bw + 12, bh + 12, INK, arm=10, sw=1.5))
    b.append(text("Book a mapping call  →", bx + bw / 2, by + bh / 2 + 6, 17, ARCH(600, 104), "#fffdf8", "middle")[0])
    b.append(text("octyn.co", bx + bw, by - 22, 14, MONO(400), MUTE, anchor="end")[0])
    write("close.svg", svg(W, H, "".join(b), "It starts with the Consult: a map of your operation, and one fixed price in writing. Book a mapping call at octyn.co."))

os.makedirs(OUT, exist_ok=True)
hero(); systems(); close()
