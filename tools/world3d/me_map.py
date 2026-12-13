#!/usr/bin/env python3
"""Draw our own Middle-earth reference map for the 3D World (no copied map art).

Geography is hand-placed from the books, in miles from Edoras (x east, y south).
The map is fitted to the 3D World layout with anchors.json (one lore spot per
region) and a moves file, then written as a webp plus the fit numbers for 041.

  python3 tools/world3d/me_map.py TILES.json OUT.webp
TILES.json: {"R": [[at, x, y, w, h], ...]} region rectangles in world px
(dump them from World3D.view.api.regions with the arrangement you fit to).
Prints the ME_MAP constant to paste into 041-world3djs.html.
"""
import json, math, random, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
X0, Y0, X1, Y1 = -620, -820, 820, 380          # map extent in miles
OUTW = 4096
SS = 2                                          # supersample
PPM = OUTW / (X1 - X0) * SS                     # pixels per mile while drawing
W, H = int((X1 - X0) * PPM), int((Y1 - Y0) * PPM)

def P(x, y): return ((x - X0) * PPM, (y - Y0) * PPM)
def PL(pts): return [P(*p) for p in pts]

def smooth(pts, n=6):
    """Catmull-Rom through the points, for rivers, coasts and ridges."""
    out = []
    pts = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(pts[-2]); return out

# ---------------------------------------------------------------- geography
SEA = [(-620, 100), (-540, 132), (-470, 172), (-425, 232), (-398, 300), (-372, 345), (-330, 332), (-262, 300), (-180, 286), (-100, 292),
       (-20, 282), (30, 288), (62, 305), (100, 300), (150, 306), (225, 300), (300, 292), (370, 302), (412, 326), (480, 344), (560, 358), (700, 368), (820, 376)]
ANDUIN = [(-62, -820), (-56, -640), (-50, -440), (-20, -360), (40, -300), (100, -245), (160, -200), (205, -158), (232, -128), (262, -82), (298, -32),
          (340, 12), (354, 34), (347, 60), (350, 100), (358, 170), (365, 235), (388, 282), (410, 326)]
RIVERS = {
    "Isen": [(-130, -112), (-125, -95), (-124, -55), (-140, -20), (-200, 12), (-300, 62), (-420, 122), (-520, 142)],
    "Entwash": [(-38, -172), (40, -122), (120, -72), (200, -42), (290, -30)],
    "Snowbourne": [(5, 18), (0, 0), (28, -40), (58, -86), (72, -100)],
    "Limlight": [(-62, -232), (0, -262), (60, -282)],
    "Celebrant": [(-170, -362), (-120, -378), (-80, -392), (-50, -405)],
    "Morgulduin": [(393, 42), (372, 50), (350, 56)],
    "Erui": [(292, 66), (318, 128), (350, 190), (362, 222)],
}
MISTY = [(-135, -112), (-150, -170), (-165, -250), (-175, -320), (-180, -370), (-190, -440), (-200, -540), (-210, -650), (-225, -830)]
WHITE = [(305, 52), (270, 62), (230, 58), (180, 54), (120, 50), (60, 44), (20, 42), (-30, 28), (-80, 4), (-100, -14), (-150, 4), (-200, 42),
         (-250, 100), (-300, 170), (-345, 250), (-372, 322)]
EPHEL = [(395, -150), (404, -80), (410, 0), (410, 40), (415, 100), (440, 150), (520, 162), (620, 170), (760, 180), (830, 184)]
LITHUI = [(395, -150), (460, -172), (560, -178), (680, -172), (830, -162)]
MORDOR = [(400, -150), (830, -160), (830, 180), (440, 152), (412, 100), (410, 40), (406, -80)]
GORGOROTH = [(420, -140), (560, -150), (580, -60), (540, 40), (460, 60), (425, 0)]
ROHAN = [(-110, -110), (-40, -125), (60, -160), (150, -200), (200, -196), (190, -120), (172, -58), (110, -6), (64, 26), (20, 34), (-80, 0), (-120, -40)]
FANGORN = [(-135, -212), (-92, -242), (-42, -222), (-24, -172), (-44, -120), (-100, -110), (-128, -140)]
MIRKWOOD = [(60, -830), (410, -830), (390, -650), (310, -566), (150, -560), (78, -650)]
WOODS = [((-90, -382), 36), ((255, 18), 15), ((62, 28), 8), ((372, -60), 14), ((378, 0), 10), ((385, 90), 12)]
NURNEN = (650, 110, 62, 30)
EMYN_MUIL = [(180, -185), (215, -200), (260, -185), (285, -140), (270, -110), (225, -105), (190, -130)]
DEAD_MARSHES = [(300, -190), (360, -200), (380, -165), (330, -150)]
ROADS = [
    [(-125, -95), (-124, -55), (-60, -22), (0, 0), (60, 12), (140, 16), (210, 12), (280, 28), (320, 42)],   # Great West Road
    [(320, 42), (355, 35), (380, 40), (393, 42)],                                                           # to Osgiliath and Morgul
    [(380, 40), (388, -60), (395, -148)],                                                                   # north to the Morannon
    [(320, 42), (330, 120), (365, 235)],                                                                    # south to Pelargir
    [(-450, -650), (-345, -640), (-240, -622)],                                                             # East Road, Weathertop to Rivendell
]
REALMS = [("ROHAN", (70, -70), 54, 0), ("GONDOR", (200, 175), 54, 0), ("MORDOR", (680, -100), 60, 0), ("ANÓRIEN", (196, -20), 22, 0),
          ("ITHILIEN", (368, -112), 20, -80), ("LEBENNIN", (255, 252), 24, 0), ("ENEDWAITH", (-420, -60), 30, 0), ("EREGION", (-330, -470), 28, 0),
          ("RHOVANION", (400, -470), 34, 0), ("WESTFOLD", (-40, -46), 18, 0), ("DAGORLAD", (420, -240), 22, 0)]
NATURE = [("Misty Mountains", (-232, -500), 30, -84), ("White Mountains", (90, 76), 28, -4), ("Ephel Dúath", (430, 115), 22, -60),
          ("Ered Lithui", (600, -205), 24, 0), ("Fangorn", (-80, -178), 26, 0), ("Lothlórien", (-90, -382), 22, 0), ("Mirkwood", (240, -700), 34, 0),
          ("Emyn Muil", (232, -212), 18, 0), ("Dead Marshes", (340, -178), 16, 0), ("Gorgoroth", (490, -40), 22, 0), ("Sea of Núrnen", (650, 112), 18, 0),
          ("Bay of Belfalas", (60, 345), 28, 0), ("Gap of Rohan", (-180, -72), 18, 0), ("Anduin", (130, -238), 20, -36), ("Isen", (-275, 50), 16, -26),
          ("Entwash", (110, -90), 15, -30), ("Drúadan Forest", (262, 0), 12, 0), ("Brown Lands", (130, -380), 22, 0)]
PLACES = [("Isengard", (-125, -95)), ("Helm's Deep", (-95, -35)), ("Edoras", (0, 0)), ("Dunharrow", (5, 18)), ("Erech", (-30, 130)),
          ("Minas Tirith", (320, 42)), ("Osgiliath", (355, 35)), ("Harlond", (335, 64)), ("Minas Morgul", (393, 42)), ("Cirith Ungol", (408, 26)),
          ("Black Gate", (395, -150)), ("Mount Doom", (500, 0)), ("Barad-dûr", (570, -32)), ("Pelargir", (365, 235)), ("Dol Amroth", (60, 292)),
          ("Rauros", (232, -128)), ("Amon Hen", (212, -142)), ("Henneth Annûn", (382, -38)), ("Moria", (-178, -365)), ("Rivendell", (-240, -622)),
          ("Weathertop", (-450, -650))]
PLACES = [p for p in PLACES if p[0] != "Hornburg"]
BEACONS = [(275, 12), (245, 14), (212, 18), (175, 24), (140, 28), (100, 30), (62, 24)]

# ---------------------------------------------------------------- drawing
INK = (58, 42, 26, 255)
def font(sz, bold=False, italic=False):
    name = "LiberationSerif-" + ("BoldItalic" if bold and italic else "Bold" if bold else "Italic" if italic else "Regular") + ".ttf"
    return ImageFont.truetype("/usr/share/fonts/truetype/liberation/" + name, int(sz * PPM * 0.28 * 3.4))

def main(tiles_path, out_path):
    rnd = random.Random(7)
    img = Image.new("RGBA", (W, H), (214, 196, 154, 255))
    d = ImageDraw.Draw(img)
    # parchment mottling
    noise = Image.effect_noise((W // 64, H // 64), 30).resize((W, H), Image.BICUBIC)
    img = Image.composite(Image.new("RGBA", (W, H), (196, 174, 128, 255)), img, noise.point(lambda v: max(0, min(255, (v - 110) * 2))))
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(PL(smooth(ROHAN, 8)), fill=(190, 186, 120, 120))
    d.polygon(PL(MORDOR), fill=(96, 78, 62, 255))
    d.polygon(PL(smooth(GORGOROTH, 8)), fill=(70, 56, 46, 255))
    for i in range(160):   # ash speckle
        x, y = rnd.uniform(430, 800), rnd.uniform(-140, 150)
        r = rnd.uniform(1, 3) * PPM; cx, cy = P(x, y); d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(50, 40, 34, 90))
    sea = smooth(SEA, 6) + [(X1 + 10, Y1 + 10), (X0 - 10, Y1 + 10)]
    d.polygon(PL(sea), fill=(122, 150, 160, 255))
    d.line(PL(smooth(SEA, 6)), fill=INK, width=int(1.6 * PPM))
    for k in range(1, 4):   # coast ripples
        d.line([(x, y + k * 5 * PPM) for x, y in PL(smooth(SEA, 6))], fill=(80, 110, 125, 110 - k * 25), width=int(0.8 * PPM))
    cx, cy = P(NURNEN[0], NURNEN[1]); d.ellipse([cx - NURNEN[2] * PPM, cy - NURNEN[3] * PPM, cx + NURNEN[2] * PPM, cy + NURNEN[3] * PPM], fill=(92, 104, 100, 255), outline=INK, width=int(1.2 * PPM))
    for pts in (DEAD_MARSHES,):
        for i in range(40):
            x = rnd.uniform(300, 375); y = rnd.uniform(-195, -152); px, py = P(x, y)
            d.line([px - 3 * PPM, py, px + 3 * PPM, py], fill=(70, 96, 90, 200), width=int(0.8 * PPM))
    # woods
    def trees(poly=None, circle=None, n=300):
        pts = []
        for i in range(n * 6):
            if poly:
                xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
                x, y = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
                if not inside(x, y, poly): continue
            else:
                (ox, oy), r = circle; a = rnd.uniform(0, 6.283); rr = r * math.sqrt(rnd.random()); x, y = ox + rr * math.cos(a), oy + rr * math.sin(a)
            pts.append((x, y))
            if len(pts) >= n: break
        for x, y in sorted(pts, key=lambda p: p[1]):
            px, py = P(x, y); r = rnd.uniform(3.2, 4.6) * PPM
            d.ellipse([px - r, py - r, px + r, py + r * 0.9], fill=(rnd.randint(84, 104), rnd.randint(108, 126), rnd.randint(62, 74), 255), outline=(46, 58, 32, 255), width=max(1, int(0.6 * PPM)))
            d.line([px, py + r * 0.9, px, py + r * 1.4], fill=(60, 44, 28, 255), width=max(1, int(0.7 * PPM)))
    trees(poly=FANGORN, n=420)
    trees(poly=MIRKWOOD, n=1400)
    for c in WOODS: trees(circle=c, n=int(c[1] * c[1] * 0.35) + 6)
    # rivers
    for pts in [ANDUIN] + list(RIVERS.values()):
        s = smooth(pts, 8); wdt = 2.6 if pts is ANDUIN else 1.5
        d.line(PL(s), fill=(60, 96, 128, 255), width=int(wdt * PPM), joint="curve")
    # mountains
    def ridge(pts, wide=18, step=7, big=1.0, dark=False):
        s = smooth(pts, 10); acc = 0; peaks = []
        for i in range(1, len(s)):
            seg = math.dist(s[i - 1], s[i]); acc += seg
            while acc >= step:
                acc -= step; t = 1 - acc / max(seg, 1e-6); x = s[i - 1][0] + (s[i][0] - s[i - 1][0]) * t; y = s[i - 1][1] + (s[i][1] - s[i - 1][1]) * t
                for j in range(2):
                    off = rnd.uniform(-wide, wide) * (0.5 if j else 1)
                    dx, dy = s[i][0] - s[i - 1][0], s[i][1] - s[i - 1][1]; L = math.hypot(dx, dy) or 1
                    peaks.append((x - dy / L * off + rnd.uniform(-2, 2), y + dx / L * off + rnd.uniform(-2, 2), rnd.uniform(0.75, 1.2) * big * (1.15 - abs(off) / wide * 0.4)))
        for x, y, sc in sorted(peaks, key=lambda p: p[1]):
            hgt, half = 11 * sc, 7.5 * sc; bx, by = P(x, y); tx, ty = bx + rnd.uniform(-1, 1) * PPM, by - hgt * PPM
            l = (bx - half * PPM, by); r = (bx + half * PPM, by)
            d.polygon([l, (tx, ty), (bx + 1.5 * PPM, by)], fill=(120, 108, 96, 255) if dark else (236, 222, 192, 255))
            d.polygon([(tx, ty), r, (bx + 1.5 * PPM, by)], fill=(64, 52, 44, 255) if dark else (140, 118, 90, 255))
            d.line([l, (tx, ty), r], fill=INK, width=max(1, int(0.9 * PPM)))
    ridge(MISTY, wide=20, step=7, big=1.15)
    ridge(WHITE, wide=16, step=6.5, big=1.0)
    ridge(LITHUI, wide=12, step=7, big=0.95, dark=True)
    ridge(EPHEL, wide=9, step=6, big=0.9, dark=True)
    ridge(EMYN_MUIL, wide=6, step=8, big=0.55)
    # Mount Doom
    bx, by = P(500, 6)
    d.polygon([(bx - 22 * PPM, by), (bx - 4 * PPM, by - 26 * PPM), (bx + 4 * PPM, by - 26 * PPM), (bx + 22 * PPM, by)], fill=(70, 40, 30, 255), outline=INK)
    d.polygon([(bx - 4 * PPM, by - 26 * PPM), (bx + 4 * PPM, by - 26 * PPM), (bx + 2 * PPM, by - 20 * PPM), (bx - 2 * PPM, by - 20 * PPM)], fill=(230, 100, 40, 255))
    # Barad-dur
    bx, by = P(570, -26)
    d.polygon([(bx - 4 * PPM, by), (bx - 2.4 * PPM, by - 22 * PPM), (bx, by - 27 * PPM), (bx + 2.4 * PPM, by - 22 * PPM), (bx + 4 * PPM, by)], fill=(28, 22, 20, 255))
    # roads
    for pts in ROADS:
        s = smooth(pts, 10); acc = 0; on = True
        for i in range(1, len(s)):
            if on: d.line([P(*s[i - 1]), P(*s[i])], fill=(120, 76, 40, 230), width=int(1.3 * PPM))
            acc += math.dist(s[i - 1], s[i])
            if acc > 4: acc = 0; on = not on
    # beacons
    for x, y in BEACONS:
        px, py = P(x, y + 4); d.polygon([(px - 2.2 * PPM, py), (px, py - 5 * PPM), (px + 2.2 * PPM, py)], fill=(240, 150, 40, 255), outline=INK)
    # labels
    def label(text, xy, size, rot=0, color=INK, bold=False, italic=False, halo=True):
        f = font(size, bold, italic)
        bb = d.textbbox((0, 0), text, font=f); tw, th = bb[2] - bb[0] + 40, bb[3] - bb[1] + 40
        t = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); td = ImageDraw.Draw(t)
        if halo: td.text((20 - bb[0], 20 - bb[1]), text, font=f, fill=(230, 214, 176, 210), stroke_width=int(size * 0.12 * PPM * 0.3) + 2, stroke_fill=(230, 214, 176, 170))
        td.text((20 - bb[0], 20 - bb[1]), text, font=f, fill=color)
        if rot: t = t.rotate(rot, expand=True, resample=Image.BICUBIC)
        px, py = P(*xy); img.alpha_composite(t, (int(px - t.width / 2), int(py - t.height / 2)))
    for name, xy, sz, rot in REALMS:
        label(" ".join(name), xy, sz, rot, color=(240, 214, 160, 255) if name == "MORDOR" else (92, 52, 30, 255), bold=True, halo=name != "MORDOR")
    for name, xy, sz, rot in NATURE:
        dark = name in ("Gorgoroth", "Sea of Núrnen")
        label(name, xy, sz, rot, color=(236, 220, 190, 255) if dark else (60, 56, 40, 255), italic=True, halo=not dark)
    for name, (x, y) in PLACES:
        px, py = P(x, y); r = 3.2 * PPM
        d.ellipse([px - r, py - r, px + r, py + r], fill=(170, 30, 24, 255), outline=(250, 236, 200, 255), width=max(1, int(0.9 * PPM)))
        dx, dy = {"Isengard": (-34, -6), "Helm's Deep": (-40, 8), "Minas Tirith": (-30, 11), "Osgiliath": (2, -11), "Harlond": (10, 12),
                  "Minas Morgul": (30, 13), "Cirith Ungol": (34, -6), "Henneth Annûn": (-36, -8), "Amon Hen": (-30, -4), "Rauros": (26, 6),
                  "Dunharrow": (8, 11), "Pelargir": (6, 11)}.get(name, (6, -10))
        inm = 420 < x < 830 and -140 < y < 150
        label(name, (x + dx, y + dy), 13, 0, color=(250, 232, 196, 255) if inm else (40, 26, 14, 255), bold=True, halo=not inm)
    # frame
    d = ImageDraw.Draw(img); d.rectangle([0, 0, W - 1, H - 1], outline=(92, 66, 30, 255), width=int(4 * PPM))
    out = img.resize((W // SS, H // SS), Image.LANCZOS).convert("RGB")
    out.save(out_path, "WEBP", quality=82, method=6)
    # fit
    a = json.load(open(os.path.join(HERE, "anchors.json"))); t = json.load(open(tiles_path))
    C = {r[0]: (r[1] + r[3] / 2, r[2] + r[4] / 2) for r in t["R"]}
    Pp = [(v[0], v[1], *C[int(k)]) for k, v in a.items() if k != "_" and int(k) in C]
    n = len(Pp); mx = sum(p[0] for p in Pp) / n; my = sum(p[1] for p in Pp) / n; qx = sum(p[2] for p in Pp) / n; qy = sum(p[3] for p in Pp) / n
    s = sum((p[0] - mx) * (p[2] - qx) + (p[1] - my) * (p[3] - qy) for p in Pp) / sum((p[0] - mx) ** 2 + (p[1] - my) ** 2 for p in Pp)
    tx, ty = qx - s * mx, qy - s * my
    print(json.dumps({"x": round(s * X0 + tx), "y": round(s * Y0 + ty), "w": round(s * (X1 - X0)), "h": round(s * (Y1 - Y0)), "ppm": round(s, 2), "n": n}))

def inside(x, y, poly):
    c = False; j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
        j = i
    return c

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
