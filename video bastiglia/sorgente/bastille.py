#!/usr/bin/env python3
"""The Storming of the Bastille: animated tactical-map video (1920x1080, 30 fps).

  python3 bastille.py preview 10.0,35.5,60      # PNG stills at those seconds (./preview)
  python3 bastille.py render ../presa_della_bastiglia.mp4 [--jobs 4]
"""
import json
import math
import os
import subprocess
import sys
import wave

import cv2
import numpy as np
import skia

from kit import col, paint, lin, rad, poly, smooth, glow, flame, fbm, mix, lerp

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1920, 1080, 30
LEAD, TAIL = 0.15, 0.45
CFG = json.load(open(os.path.join(HERE, 'script.json'), encoding='utf-8'))
TIM = json.load(open(os.path.join(HERE, 'timings.json'), encoding='utf-8'))
FB = skia.Typeface.MakeFromFile('/usr/share/fonts/opentype/inter/Inter-Bold.otf')
FK = skia.Typeface.MakeFromFile('/usr/share/fonts/opentype/inter/Inter-Black.otf')
FS = skia.Typeface.MakeFromFile('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf') or FB
SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)

SEG = {}
_t = 0.0
for sh in CFG['shots']:
    d = LEAD + TIM[sh['id']]['duration'] + TAIL
    SEG[sh['id']] = dict(start=_t, dur=d)
    _t += d
TOTAL = _t + 1.2
NFR = int(TOTAL * FPS)


def cue(seg, word, n=1, end=False):
    """Absolute time when `word` (n-th occurrence) is spoken in segment `seg`."""
    k = 0
    for w in TIM[seg]['words']:
        if w['w'].lower().strip('.,:;?!') .startswith(word.lower()):
            k += 1
            if k == n:
                return SEG[seg]['start'] + LEAD + (w['e'] if end else w['s'])
    raise KeyError(f'{seg}: {word}')


def S(seg, off=0.0):
    return SEG[seg]['start'] + off


def E(seg):
    return SEG[seg]['start'] + SEG[seg]['dur']


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def ramp(T, t0, d=0.5):
    return ease((T - t0) / d) if d > 0 else float(T >= t0)


# ======================================================================= key times
K = dict(
    camps=cue('hook', 'reggimenti'),
    muskets=cue('invalides', 'trentamila'),
    powder_arrow=cue('powder', 'polvere'),
    bastille_name=cue('powder', 'Bastiglia'),
    towers=cue('fortress', 'torri'),
    moat=cue('fortress', 'fossato'),
    defenders=cue('fortress', 'centoquattordici'),
    cannons=cue('fortress', 'quindicina'),
    launay=cue('launay', 'governatore'),
    delegates=cue('launay', 'delegati'),
    grow=S('crowd'),
    thousand=cue('crowd', 'mille'),
    climb=cue('crowd', 'salgono'),
    chains=cue('crowd', 'catene'),
    fall=cue('fire', 'ponte'),
    invade=cue('fire', 'invade'),
    fire=cue('fire', 'fuoco'),
    gardes=cue('gardes', 'rinforzi'),
    hulin=cue('gardes', 'Hulin'),
    aim=cue('gardes', 'puntano'),
    threat=cue('surrender', 'polvere'),
    cede=cue('surrender', 'cede'),
    lower=cue('surrender', 'abbassa'),
    enter=S('enter'),
    seven=cue('enter', 'sette'),
    toll=S('toll'),
    one=cue('toll', 'uno'),
    launay_dead=cue('toll', 'ucciso'),
    rien=cue('rien', 'niente'),
    revolution=cue('rien', 'Rivoluzione'),
)

# ======================================================================= maps

MAPS = {}
R_IMG = {'france': 0.6, 'city': 1.0, 'detail': 1.4}     # pre-render resolution per world unit


def surface(w, h):
    return skia.Surface.MakeRaster(skia.ImageInfo.Make(int(w), int(h), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))


def terrain(w, h, seed, base=(118, 134, 84), hi=(168, 176, 118), lo=(70, 88, 52), scale=1.0):
    """Hill-shaded green terrain with contour lines (numpy RGB)."""
    s = 4
    hgt = fbm(h // s, w // s, 6, 90 * scale, seed)
    hgt = cv2.GaussianBlur(hgt, (0, 0), 1.2)
    gx = np.gradient(hgt, axis=1)
    gy = np.gradient(hgt, axis=0)
    shade = np.clip(0.5 + (-gx * 0.7 - gy * 0.7) * 60, 0, 1)
    k = shade[..., None]
    rgb = np.array(lo, np.float32) * (1 - k) + np.array(hi, np.float32) * k
    rgb = rgb * 0.55 + np.array(base, np.float32) * 0.45
    cont = np.abs(((hgt * 26) % 1.0) - 0.5) < 0.035
    rgb[cont] = rgb[cont] * 0.86
    rgb = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_CUBIC)
    return np.clip(rgb, 0, 255).astype(np.uint8)


def img_from_rgb(rgb):
    a = np.dstack([rgb, np.full(rgb.shape[:2] + (1,), 255, np.uint8)])
    return skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType)


# ---------------------------------------------------------------- France
FRANCE = [(1050, 250), (1180, 330), (1330, 420), (1500, 520), (1560, 640), (1570, 800), (1500, 980), (1560, 1080), (1600, 1300), (1640, 1480),
          (1620, 1600), (1480, 1650), (1350, 1690), (1200, 1640), (1100, 1690), (1020, 1780), (900, 1780), (760, 1740), (600, 1720), (480, 1660),
          (500, 1500), (470, 1330), (420, 1200), (330, 1080), (230, 990), (140, 900), (190, 830), (330, 830), (460, 840), (520, 720), (560, 640),
          (700, 620), (820, 540), (880, 430), (960, 330)]
PARIS_F = (985, 610)
VERSAILLES_F = (955, 628)


def build_france():
    w, h = 2400, 2400
    r = R_IMG['france']
    s = surface(w * r, h * r)
    c = s.getCanvas()
    c.scale(r, r)
    c.drawRect(skia.Rect.MakeWH(w, h), lin((0, 0), (0, h), [(40, 78, 120), (30, 64, 104)]))
    land = terrain(int(w * r), int(h * r), 3, base=(120, 128, 96), hi=(160, 166, 130), lo=(80, 90, 70), scale=1.4)
    limg = img_from_rgb(land)
    europe = poly([(900, 120), (2500, 60), (2500, 2500), (1500, 2500), (1600, 1700), (1380, 1700), (1150, 1660), (980, 1800), (760, 1760), (500, 1700), (420, 2000),
                   (150, 1850), (50, 1800), (60, 1700), (450, 1660), (480, 1300), (140, 900), (520, 700), (850, 450)])
    britain = smooth([(560, 150), (720, 60), (800, 200), (880, 330), (900, 420), (760, 480), (560, 520), (420, 470), (520, 380), (470, 260)])
    for pth in (europe, britain):
        c.save()
        c.clipPath(pth, doAntiAlias=True)
        c.scale(1 / r, 1 / r)
        c.drawImage(limg, 0, 0)
        c.restore()
        c.drawPath(pth, paint((255, 255, 255), 25))
    fr = poly(FRANCE)
    c.save()
    c.clipPath(fr, doAntiAlias=True)
    green = terrain(int(w * r), int(h * r), 5, scale=1.4)
    c.scale(1 / r, 1 / r)
    c.drawImage(img_from_rgb(green), 0, 0)
    c.restore()
    c.drawPath(fr, paint((20, 30, 20), 160, stroke=6))
    return s.makeImageSnapshot(), (w, h)


# ---------------------------------------------------------------- Paris 1789
SEINE = [(3800, 1700), (3300, 1590), (2900, 1500), (2550, 1430), (2280, 1395), (2050, 1360), (1750, 1335), (1450, 1320), (1180, 1350), (920, 1430),
         (680, 1480), (430, 1420), (200, 1280), (-200, 1120)]
CITY_C = (1900, 1350)
WALL = (1650, 1020)
LM = dict(invalides=(900, 1660), champ=(560, 1760), tuileries=(1450, 1235), hotel=(2060, 1285), notre=(2090, 1372), bastille=(2760, 1185),
          faubourg=(3150, 1160))
RUE_SA = [(2060, 1285), (2300, 1255), (2550, 1220), (2740, 1190)]


def street_network(rng, n, center, radii, exclude=None):
    pts = []
    while len(pts) < n:
        x, y = rng.uniform(-1, 1, 2)
        if x * x + y * y < 1:
            pts.append((center[0] + x * radii[0], center[1] + y * radii[1]))
    rect = (int(center[0] - radii[0] - 10), int(center[1] - radii[1] - 10), int(2 * radii[0] + 20), int(2 * radii[1] + 20))
    sub = cv2.Subdiv2D(rect)
    for p in pts:
        sub.insert((float(p[0]), float(p[1])))
    edges = []
    for e in sub.getEdgeList():
        x1, y1, x2, y2 = e
        if math.hypot(x2 - x1, y2 - y1) < 260:
            edges.append((x1, y1, x2, y2))
    return edges


def build_city():
    w, h = 3600, 2400
    r = R_IMG['city']
    s = surface(w * r, h * r)
    c = s.getCanvas()
    c.drawImage(img_from_rgb(terrain(int(w * r), int(h * r), 11, scale=1.0)), 0, 0)
    c.scale(r, r)
    # fields outside the wall
    rng = np.random.default_rng(4)
    for _ in range(260):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        dx, dy = (x - CITY_C[0]) / WALL[0], (y - CITY_C[1]) / WALL[1]
        if dx * dx + dy * dy < 1.05:
            continue
        c.save()
        c.translate(x, y)
        c.rotate(rng.uniform(-30, 30))
        c.drawRect(skia.Rect.MakeXYWH(-60, -30, rng.uniform(80, 160), rng.uniform(40, 80)), paint(mix((150, 150, 96), (110, 130, 80), rng.random()), 110))
        c.restore()
    # urban fabric inside the wall
    city = skia.Path()
    city.addOval(skia.Rect.MakeLTRB(CITY_C[0] - WALL[0] * 0.92, CITY_C[1] - WALL[1] * 0.92, CITY_C[0] + WALL[0] * 0.92, CITY_C[1] + WALL[1] * 0.92))
    c.drawPath(city, paint((196, 176, 140)))
    c.save()
    c.clipPath(city, doAntiAlias=True)
    c.drawPath(city, paint((232, 220, 192)))           # street colour underneath
    pts = []
    while len(pts) < 3600:
        x, y = rng.normal(0, 0.46, 2)
        if x * x + y * y < 1:
            pts.append((CITY_C[0] + x * WALL[0], CITY_C[1] + y * WALL[1]))
    sub = cv2.Subdiv2D((int(CITY_C[0] - WALL[0] - 50), int(CITY_C[1] - WALL[1] - 50), int(2 * WALL[0] + 100), int(2 * WALL[1] + 100)))
    for p_ in pts:
        sub.insert((float(p_[0]), float(p_[1])))
    facets, centers = sub.getVoronoiFacetList([])
    for fpts, cen in zip(facets, centers):
        shrink = [(cen[0] + (x - cen[0]) * 0.9, cen[1] + (y - cen[1]) * 0.9) for x, y in fpts]
        colr = mix((186, 150, 116), (160, 120, 92), rng.random())
        c.drawPath(poly(shrink), paint(colr))
        c.drawPath(poly(shrink), paint((120, 88, 64), 120, stroke=2))
        # courtyards / roof divisions
        if rng.random() < 0.6:
            c.drawLine(shrink[0][0], shrink[0][1], cen[0], cen[1], paint((140, 104, 78), 120, stroke=2))
    c.restore()
    c.drawPath(city, paint((90, 70, 50), 160, stroke=4))
    # Fermiers-généraux wall (dashed)
    wall = skia.Path()
    wall.addOval(skia.Rect.MakeLTRB(CITY_C[0] - WALL[0], CITY_C[1] - WALL[1], CITY_C[0] + WALL[0], CITY_C[1] + WALL[1]))
    wp = paint((70, 50, 40), 200, stroke=6)
    wp.setPathEffect(skia.DashPathEffect.Make([30, 18], 0))
    c.drawPath(wall, wp)
    # boulevards
    c.drawPath(smooth([(2760, 1185), (2600, 900), (2250, 760), (1800, 730), (1450, 860), (1350, 1100)], closed=False), paint((236, 226, 196), stroke=16))
    # rue Saint-Antoine
    c.drawPath(smooth(RUE_SA, closed=False), paint((246, 236, 206), stroke=18))
    # Seine
    sp = smooth(SEINE, closed=False)
    c.drawPath(sp, paint((60, 110, 150), stroke=96))
    c.drawPath(sp, paint((90, 146, 186), stroke=70))
    for cx, cy, rx, ry, ang in ((2060, 1372, 210, 46, 6), (2300, 1405, 110, 34, 8)):
        c.save()
        c.translate(cx, cy)
        c.rotate(ang)
        c.drawOval(skia.Rect.MakeLTRB(-rx, -ry, rx, ry), paint((196, 176, 140)))
        c.drawOval(skia.Rect.MakeLTRB(-rx, -ry, rx, ry), paint((90, 70, 50), 140, stroke=3))
        c.restore()
    # bridges
    for x in (1460, 1760, 2000, 2200, 2400):
        c.drawLine(x, 1260, x + 10, 1440, paint((210, 196, 166), stroke=12))
    # landmarks
    inv = LM['invalides']
    c.drawRect(skia.Rect.MakeXYWH(inv[0] - 110, inv[1] - 60, 220, 120), paint((214, 200, 170)))
    c.drawRect(skia.Rect.MakeXYWH(inv[0] - 30, inv[1] - 150, 60, 90), paint((214, 200, 170)))
    c.drawCircle(inv[0], inv[1] - 10, 38, paint((190, 160, 80)))
    c.drawRect(skia.Rect.MakeXYWH(inv[0] - 70, inv[1] - 260, 140, 110), paint((150, 160, 100)))     # esplanade
    ch = LM['champ']
    c.drawRect(skia.Rect.MakeXYWH(ch[0] - 160, ch[1] - 60, 320, 120), paint((170, 166, 110)))
    tu = LM['tuileries']
    c.drawRect(skia.Rect.MakeXYWH(tu[0] - 160, tu[1] - 40, 320, 60), paint((214, 200, 170)))
    c.drawRect(skia.Rect.MakeXYWH(tu[0] - 400, tu[1] - 30, 240, 70), paint((120, 150, 90)))
    ho = LM['hotel']
    c.drawRect(skia.Rect.MakeXYWH(ho[0] - 45, ho[1] - 30, 90, 50), paint((214, 200, 170)))
    nd = LM['notre']
    c.drawRect(skia.Rect.MakeXYWH(nd[0] - 40, nd[1] - 16, 80, 32), paint((200, 190, 170)))
    b = LM['bastille']
    c.drawRect(skia.Rect.MakeXYWH(b[0] - 40, b[1] - 20, 80, 40), paint((70, 70, 76)))
    for k in range(4):
        for sgn in (-1, 1):
            c.drawCircle(b[0] - 36 + k * 24, b[1] + sgn * 20, 8, paint((60, 60, 66)))
    return s.makeImageSnapshot(), (w, h)


# ---------------------------------------------------------------- Bastille tactical plan
FX0, FX1, FY0, FY1 = 1420, 1820, 810, 990            # fortress body
TOWERS = [(FX0, FY0), (1553, FY0 - 6), (1687, FY0 - 6), (FX1, FY0), (FX0, FY1), (1553, FY1 + 6), (1687, FY1 + 6), (FX1, FY1)]
AVANCEE = (1120, 640, 1330, 760)                    # outer court (entered from rue Saint-Antoine)
GOUV = (1150, 780, 1330, 960)                       # governor's court, next to the fortress
SHOP = (1335, 640, 1410, 740)                       # the shop whose roof the attackers climbed
BRIDGE1 = (1150, 760, 1330, 780)                    # outer drawbridge (chains cut)
BRIDGE2 = (1330, 885, 1420, 915)                    # main drawbridge over the moat
GATE = (1410, 900)
POWDER = (1700, 900)
STREET_Y = (560, 630)                               # rue Saint-Antoine


def build_detail():
    w, h = 3000, 2000
    r = R_IMG['detail']
    s = surface(w * r, h * r)
    c = s.getCanvas()
    c.drawImage(img_from_rgb(terrain(int(w * r), int(h * r), 21, scale=0.8)), 0, 0)
    c.scale(r, r)
    rng = np.random.default_rng(8)

    def block(x0, y0, x1, y1, color=(196, 160, 120)):
        c.drawRect(skia.Rect.MakeLTRB(x0 + 8, y0 + 10, x1 + 8, y1 + 10), paint((30, 30, 20), 70))
        c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), paint(color))
        # roofs: little ridge lines
        for k in range(int((x1 - x0) / 26)):
            c.drawLine(x0 + 10 + k * 26, y0 + 4, x0 + 10 + k * 26, y1 - 4, paint(mix(color, (0, 0, 0), 0.25), 120, stroke=2))
        c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), paint((90, 60, 40), 160, stroke=2))

    # streets (sand)
    c.drawRect(skia.Rect.MakeLTRB(0, STREET_Y[0], w, STREET_Y[1]), paint((224, 206, 168)))
    c.drawRect(skia.Rect.MakeLTRB(980, 0, 1060, STREET_Y[0]), paint((224, 206, 168)))
    c.drawRect(skia.Rect.MakeLTRB(2050, STREET_Y[1], 2130, h), paint((224, 206, 168)))
    c.drawPath(smooth([(1950, 560), (2200, 400), (2600, 300), (3100, 260)], closed=False), paint((224, 206, 168), stroke=70))       # boulevard
    # Marais blocks (west, north of the street)
    for bx in range(0, 960, 160):
        for by in range(60, 540, 130):
            block(bx + rng.uniform(0, 20), by + rng.uniform(0, 15), bx + 130 + rng.uniform(-10, 10), by + 105)
    for bx in range(1080, 1960, 150):
        for by in range(60, 540, 130):
            if bx > 1700 and by > 300:
                continue
            block(bx + rng.uniform(0, 15), by, bx + 125, by + 105)
    # faubourg Saint-Antoine (east)
    for bx in range(2160, 3000, 150):
        for by in range(660, 1900, 140):
            block(bx, by + rng.uniform(0, 15), bx + 120, by + 110, (190, 150, 112))
    for bx in range(2000, 3000, 160):
        block(bx, 380 + (bx % 3) * 20, bx + 130, 530)
    # south-west blocks (rue Saint-Antoine south side)
    for bx in range(0, 1080, 150):
        for by in range(660, 1500, 140):
            block(bx + rng.uniform(0, 15), by, bx + 120, by + 110)
    # Arsenal + gardens (south)
    c.drawRect(skia.Rect.MakeLTRB(1150, 1200, 1950, 1560), paint((120, 150, 90)))
    for k in range(14):
        for j in range(5):
            c.drawCircle(1180 + k * 55, 1240 + j * 70, 16, paint((70, 110, 60)))
    block(1100, 1600, 1950, 1760, (206, 186, 150))
    # Seine (bottom)
    c.drawPath(smooth([(-100, 1880), (900, 1840), (1900, 1900), (3100, 1960)], closed=False), paint((70, 120, 160), stroke=160))
    c.drawPath(smooth([(-100, 1880), (900, 1840), (1900, 1900), (3100, 1960)], closed=False), paint((96, 150, 190), stroke=120))
    # courts
    for (x0, y0, x1, y1) in (AVANCEE, GOUV):
        c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), paint((216, 200, 166)))
        c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), paint((120, 100, 80), stroke=8))
    c.drawRect(skia.Rect.MakeLTRB(1200, STREET_Y[1] - 2, 1260, AVANCEE[1] + 4), paint((216, 200, 166)))     # gate from the street
    block(*SHOP, (178, 130, 100))
    block(1100, 980, 1330, 1120, (186, 160, 128))      # governor's house
    # moat
    m = 70
    moat = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(FX0 - m, FY0 - m, FX1 + m, FY1 + m), 50, 50)
    c.drawRRect(moat, paint((70, 104, 120)))
    c.drawRRect(moat, paint((40, 60, 70), stroke=6))
    # fortress body
    c.drawRect(skia.Rect.MakeLTRB(FX0 + 14, FY0 + 18, FX1 + 14, FY1 + 18), paint((20, 20, 20), 110))
    c.drawRect(skia.Rect.MakeLTRB(FX0, FY0, FX1, FY1), paint((96, 96, 100)))
    c.drawRect(skia.Rect.MakeLTRB(FX0 + 50, FY0 + 40, FX1 - 50, FY1 - 40), paint((160, 150, 130)))      # inner court
    c.drawLine(1610, FY0 + 40, 1610, FY1 - 40, paint((96, 96, 100), stroke=26))                     # dividing wing
    for x, y in TOWERS:
        c.drawCircle(x + 12, y + 16, 46, paint((20, 20, 20), 110))
        c.drawCircle(x, y, 46, paint((112, 112, 118)))
        c.drawCircle(x, y, 46, paint((60, 60, 66), stroke=5))
        for k in range(12):
            a = k / 12 * 2 * math.pi
            c.drawCircle(x + math.cos(a) * 38, y + math.sin(a) * 38, 5, paint((70, 70, 76)))
    c.drawRect(skia.Rect.MakeLTRB(FX0, FY0, FX1, FY1), paint((50, 50, 56), stroke=8))
    return s.makeImageSnapshot(), (w, h)


def maps():
    if not MAPS:
        for name, fn in (('france', build_france), ('city', build_city), ('detail', build_detail)):
            MAPS[name] = fn()
    return MAPS


# ======================================================================= camera keyframes
# (time, map, cx, cy, zoom, move_seconds)
CAMS = [
    (0.0, 'france', 1050, 1000, 0.52, 0.1),
    (S('hook', 1.0), 'france', PARIS_F[0], PARIS_F[1] + 20, 1.6, 3.6),
    (K['camps'] - 0.6, 'city', 1850, 1380, 0.56, 0.1),
    (S('invalides'), 'city', 980, 1560, 1.05, 2.0),
    (K['powder_arrow'] - 0.4, 'city', 1900, 1400, 0.64, 1.6),
    (K['bastille_name'] - 0.3, 'city', 2740, 1190, 1.5, 1.5),
    (S('fortress'), 'detail', 1620, 900, 1.25, 0.1),
    (K['defenders'] - 0.3, 'detail', 1600, 880, 1.45, 1.6),
    (S('launay'), 'detail', 1380, 840, 1.25, 2.0),
    (S('crowd'), 'detail', 1300, 740, 1.05, 2.0),
    (K['climb'] - 0.2, 'detail', 1320, 700, 1.9, 1.4),
    (S('fire'), 'detail', 1350, 800, 1.35, 1.2),
    (S('trap'), 'detail', 1420, 830, 1.5, 3.0),
    (S('gardes'), 'detail', 1150, 760, 0.85, 2.0),
    (K['aim'] - 0.3, 'detail', 1330, 860, 1.4, 1.6),
    (S('surrender'), 'detail', 1580, 880, 1.35, 1.6),
    (K['lower'] - 0.4, 'detail', 1400, 880, 1.7, 1.2),
    (S('enter'), 'detail', 1600, 890, 1.45, 1.6),
    (S('toll'), 'detail', 1550, 880, 0.72, 2.6),
    (S('rien'), 'france', 1000, 700, 1.0, 0.1),
    (S('rien', 0.2), 'france', VERSAILLES_F[0], VERSAILLES_F[1], 3.0, 3.5),
    (K['revolution'] - 0.2, 'france', 1050, 1000, 0.55, 3.0),
]


def cam_at(T):
    idx = max(i for i, k in enumerate(CAMS) if k[0] <= T)
    t0, mp, cx, cy, z, mv = CAMS[idx]
    if idx == 0:
        return mp, (cx, cy, z), None
    prev = CAMS[idx - 1]
    # pose at the end of the previous move
    p_map = prev[1]
    p_pose = (prev[2], prev[3], prev[4])
    u = ease((T - t0) / mv)
    drift = 1 + 0.025 * min(1, (T - t0) / 8)
    if p_map == mp:
        pose = (lerp(p_pose[0], cx, u), lerp(p_pose[1], cy, u), math.exp(lerp(math.log(p_pose[2]), math.log(z), u)) * drift)
        return mp, pose, None
    # map change: crossfade with a push-in
    k = ease((T - t0) / 0.8)
    old = (p_pose[0], p_pose[1], p_pose[2] * (1 + 0.6 * k))
    new = (cx, cy, z * (0.82 + 0.18 * k) * drift)
    return mp, new, (p_map, old, k)


def to_screen(pose, x, y):
    cx, cy, z = pose
    return (W / 2 + (x - cx) * z, H / 2 + (y - cy) * z)


# ======================================================================= units / overlays (world space)

def pawn(c, x, y, s, coat, hat=None, alpha=255, aim=None):
    c.drawOval(skia.Rect.MakeLTRB(x - s * 0.55, y - s * 0.18, x + s * 0.55, y + s * 0.22), paint((0, 0, 0), int(alpha * 0.35)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x - s * 0.33, y - s * 1.1, x + s * 0.33, y), s * 0.25, s * 0.25), paint(coat, alpha))
    c.drawCircle(x, y - s * 1.3, s * 0.27, paint((232, 196, 160), alpha))
    if hat:
        c.drawRect(skia.Rect.MakeLTRB(x - s * 0.36, y - s * 1.6, x + s * 0.36, y - s * 1.45), paint(hat, alpha))
    if aim:
        c.drawLine(x, y - s * 0.8, x + aim[0] * s * 0.9, y - s * 0.8 + aim[1] * s * 0.9, paint((40, 30, 20), alpha, stroke=max(1, s * 0.12)))


CROWD_COAT = [(110, 86, 64), (80, 70, 60), (140, 120, 90), (60, 60, 70), (150, 70, 60)]
RNG = np.random.default_rng(1789)
CROWD = []
for i in range(240):
    CROWD.append(dict(
        street=(RNG.uniform(700, 2000), RNG.uniform(STREET_Y[0] + 8, STREET_Y[1] - 4)),
        court=(RNG.uniform(AVANCEE[0] + 15, AVANCEE[2] - 15), RNG.uniform(AVANCEE[1] + 15, AVANCEE[3] - 10)) if i % 2 else
              (RNG.uniform(GOUV[0] + 15, GOUV[2] - 15), RNG.uniform(GOUV[1] + 15, GOUV[3] - 15)),
        inside=(RNG.uniform(FX0 + 60, FX1 - 60), RNG.uniform(FY0 + 50, FY1 - 50)),
        coat=CROWD_COAT[i % len(CROWD_COAT)], hat=((40, 60, 140) if i % 3 == 0 else (170, 40, 40) if i % 3 == 1 else None),
        appear=RNG.uniform(0, 1), into_court=RNG.random() < 0.55, delay=RNG.uniform(0, 2.4), ph=RNG.uniform(0, 6.28),
        fall=RNG.random() < 0.35, fall_t=RNG.uniform(0, 1)))
DEFENDERS = []
for k, (x, y) in enumerate(TOWERS):
    for j in range(3):
        a = j / 3 * 2 * math.pi + k
        DEFENDERS.append(dict(p=(x + math.cos(a) * 22, y + math.sin(a) * 22), coat=(120, 130, 150), hat=(30, 30, 40)))
for j in range(10):
    DEFENDERS.append(dict(p=(FX0 + 24, FY0 + 40 + j * 11), coat=(120, 130, 150), hat=(30, 30, 40)))
SWISS = [dict(p=(FX0 + 70 + (j % 4) * 18, FY0 + 90 + (j // 4) * 22), coat=(176, 40, 40), hat=(30, 30, 40)) for j in range(12)]
GARDES = [dict(o=(j % 4, j // 4)) for j in range(20)]

# muzzle flashes: deterministic schedule shared with the audio
SHOTS = []
_rng = np.random.default_rng(14)
_t = K['fire']
while _t < K['cede']:
    rate = 5.0 if _t < S('trap') + 4 else 2.4
    _t += _rng.exponential(1 / rate)
    src = TOWERS[_rng.choice([0, 4, 1, 5])] if _rng.random() < 0.6 else (FX0 + 4, _rng.uniform(FY0 + 20, FY1 - 20))
    big = _rng.random() < 0.08
    SHOTS.append((_t, src, big))
ATTACK_SHOTS = []
_t = K['fire'] + 1.5
while _t < K['cede']:
    _t += _rng.exponential(1 / 2.2)
    ATTACK_SHOTS.append((_t, (_rng.uniform(GOUV[0] + 20, GOUV[2] - 10), _rng.uniform(GOUV[1] + 20, GOUV[3] - 20))))
GARDE_CANNON = [K['aim'] + 1.2, K['aim'] + 2.6, S('surrender', 1.0)]


def crowd_count(T):
    if T < K['towers']:
        return 0
    n = 300 + 250 * ramp(T, K['launay'], 6)
    n += 420 * ramp(T, K['grow'], 4)
    return int(min(950, n))


def fallen(T):
    if T < K['fire']:
        return 0
    return int(min(98, 98 * ease((T - K['fire']) / (K['cede'] - K['fire'])) + 0.0))


def draw_detail_units(c, T, pose):
    z = pose[2]
    s = 13
    n_vis = int(len(CROWD) * crowd_count(T) / 950)
    walk = math.sin
    # crowd
    for i, p in enumerate(CROWD):
        if i >= n_vis and T < K['enter']:
            continue
        pos = p['street']
        if T > K['invade'] and p['into_court']:
            u = ease((T - K['invade'] - p['delay']) / 2.0)
            pos = (lerp(pos[0], p['court'][0], u), lerp(pos[1], p['court'][1], u))
        if T > K['lower'] + 0.8:
            u = ease((T - K['lower'] - 0.8 - p['delay'] * 0.7) / 2.5)
            src = pos
            pos = (lerp(src[0], p['inside'][0], u), lerp(src[1], p['inside'][1], u))
        alpha = 255
        if p['fall'] and p['into_court'] and T > K['fire']:
            ft = K['fire'] + p['fall_t'] * (K['cede'] - K['fire'])
            if T > ft:
                if T > K['lower']:
                    continue
                c.drawOval(skia.Rect.MakeLTRB(p['court'][0] - 9, p['court'][1] - 4, p['court'][0] + 9, p['court'][1] + 4), paint((70, 50, 40), 200))
                continue
        bob = 1.2 * walk(T * 7 + p['ph']) if T > K['invade'] else 0
        pawn(c, pos[0], pos[1] + bob, s, p['coat'], p['hat'], alpha)
    # defenders on the walls/towers
    if T > K['towers'] - 0.5 and T < K['lower'] + 1.0:
        a = int(255 * ramp(T, K['defenders'] - 0.3, 0.6))
        for d in DEFENDERS + SWISS:
            pawn(c, d['p'][0], d['p'][1], 11, d['coat'], d['hat'], a)
    if T >= K['lower'] + 1.0:
        for d in DEFENDERS[:10] + SWISS[:6]:
            pawn(c, FX0 + 120 + (DEFENDERS.index(d) if d in DEFENDERS else 12 + SWISS.index(d)) % 8 * 18, FY0 + 60 + ((DEFENDERS.index(d) if d in DEFENDERS else 12) // 8) * 20, 11, d['coat'], (240, 240, 240))
    # cannons on the towers
    if T > K['cannons'] - 0.3:
        a = int(255 * ramp(T, K['cannons'] - 0.3, 0.5))
        for x, y in TOWERS:
            c.save()
            c.translate(x, y)
            c.rotate(-150 if x < 1600 else -30)
            c.drawRoundRect(skia.Rect.MakeLTRB(34, -7, 70, 7), 3, 3, paint((24, 24, 28), a))
            c.restore()
    # gardes françaises with cannons
    if T > K['gardes']:
        u = ease((T - K['gardes']) / 5.0)
        hx = lerp(500, 1150, u)
        hy = lerp(595, 870, ease((T - K['gardes'] - 3.5) / 2.5))
        for g in GARDES:
            gx, gy = hx - g['o'][0] * 22 - g['o'][1] * 6, hy - 20 + g['o'][1] * 18 - g['o'][0] * 3
            pawn(c, gx, gy + math.sin(T * 8 + g['o'][0]) * 1.2 * (u < 1), 12, (40, 60, 150), (230, 230, 230))
        for k in range(3):
            cx, cy = hx + 30, hy - 30 + k * 30
            ang = math.degrees(math.atan2(GATE[1] - cy, GATE[0] - cx)) if T > K['aim'] else 0
            c.save()
            c.translate(cx, cy)
            c.rotate(ang)
            c.drawRect(skia.Rect.MakeLTRB(-6, -7, 46, 7), paint((40, 34, 30)))
            c.drawCircle(-4, -10, 7, paint((90, 60, 40)))
            c.drawCircle(-4, 10, 7, paint((90, 60, 40)))
            c.restore()
            if T > K['aim']:
                al = int(200 * ramp(T, K['aim'], 0.5) * (0.6 + 0.4 * math.sin(T * 6)))
                if T < K['lower']:
                    lp = paint((220, 40, 40), al, stroke=3)
                    lp.setPathEffect(skia.DashPathEffect.Make([14, 10], -T * 60))
                    c.drawLine(cx + 46, cy, GATE[0], GATE[1], lp)
        for tc in GARDE_CANNON:
            if 0 < T - tc < 0.5:
                k = (T - tc) / 0.5
                glow(c, hx + 80, hy, 120 * (1 - k), (255, 200, 120), 0.9 * (1 - k))
                glow(c, GATE[0], GATE[1], 90 * (1 - k), (255, 160, 80), 0.8 * (1 - k))
    # drawbridges
    b1 = ramp(T, K['fall'], 0.35)
    x0, y0, x1, y1 = BRIDGE1
    c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, lerp(y0 + 4, y1, b1)), paint((120, 86, 56)))
    b2 = ramp(T, K['lower'], 1.4)
    x0, y0, x1, y1 = BRIDGE2
    c.drawRect(skia.Rect.MakeLTRB(lerp(x1 - 6, x0, b2), y0, x1, y1), paint((120, 86, 56)))
    # chains cut: sparks on the gate
    if 0 < T - K['chains'] < 1.6:
        k = (T - K['chains']) / 1.6
        glow(c, 1240, 770, 70, (255, 220, 140), 0.8 * (1 - k))
    if 0 < T - K['fall'] < 2.0:
        k = (T - K['fall']) / 2.0
        c.drawCircle(1240, 770, 30 + 90 * k, paint((200, 190, 170), int(140 * (1 - k)), blur=20))
    # muzzle flashes + smoke
    for (t0, (x, y), big) in SHOTS:
        a = T - t0
        if 0 <= a < 0.16:
            glow(c, x - 40, y, 70 if big else 40, (255, 220, 150), 1.0 - a / 0.16)
        if 0 <= a < 3.0:
            k = a / 3.0
            c.drawCircle(x - 50 - 40 * k, y - 30 * k, 18 + 40 * k, paint((230, 230, 225), int(110 * (1 - k)), blur=10 + 10 * k))
    for (t0, (x, y)) in ATTACK_SHOTS:
        a = T - t0
        if 0 <= a < 0.14:
            glow(c, x + 10, y - 10, 30, (255, 220, 150), 1.0 - a / 0.14)
        if 0 <= a < 2.2:
            k = a / 2.2
            c.drawCircle(x + 20 * k, y - 20 - 20 * k, 12 + 26 * k, paint((230, 230, 225), int(80 * (1 - k)), blur=8))
    # climbers on the shop roof
    if K['climb'] < T < K['fall'] + 1:
        u = ease((T - K['climb']) / 1.5)
        for j in range(2):
            pawn(c, lerp(1360 + j * 20, 1352 + j * 18, u), lerp(625, 700 - j * 14, u), 13, (90, 70, 60), (40, 60, 140))
    # powder barrels inside the fortress
    if T > K['threat'] - 0.3 and T < K['enter'] + 2:
        a = ramp(T, K['threat'] - 0.3, 0.4)
        pulse = 0.6 + 0.4 * math.sin(T * 9)
        glow(c, POWDER[0], POWDER[1], 140, (255, 60, 40), 0.55 * a * pulse)
        for k in range(6):
            bx, by = POWDER[0] - 30 + (k % 3) * 30, POWDER[1] - 14 + (k // 3) * 28
            c.drawCircle(bx, by, 12, paint((110, 70, 40), int(255 * a)))
            c.drawCircle(bx, by, 12, paint((50, 30, 20), int(255 * a), stroke=3))
    # white flag
    if T > K['cede']:
        x, y = TOWERS[1]
        c.drawLine(x, y, x, y - 90, paint((40, 30, 20), stroke=4))
        path = skia.Path()
        path.moveTo(x, y - 88)
        for k in range(9):
            u = k / 8
            path.lineTo(x + u * 60, y - 88 + 5 * math.sin(T * 6 - u * 4) * u)
        for k in range(8, -1, -1):
            u = k / 8
            path.lineTo(x + u * 60, y - 52 + 5 * math.sin(T * 6 - u * 4) * u)
        path.close()
        c.drawPath(path, paint((250, 250, 250)))
    # the seven prisoners
    if T > K['seven'] - 0.2:
        a = int(255 * ramp(T, K['seven'] - 0.2, 0.4))
        for k in range(7):
            x, y = 1740 + (k % 4) * 20, 860 + (k // 4) * 26
            glow(c, x, y - 12, 30, (255, 240, 180), 0.5 * a / 255)
            pawn(c, x, y, 12, (220, 214, 196), None, a)


def draw_city_overlays(c, T, pose):
    # foreign regiments camped around Paris
    if T > K['camps'] - 0.3 and T < S('invalides') + 2:
        a = int(255 * ramp(T, K['camps'] - 0.3, 0.5) * (1 - ramp(T, S('invalides'), 1.5)))
        for (x, y) in ((560, 1760), (300, 1000), (900, 2150), (2500, 2250), (3300, 900), (2000, 250)):
            for j in range(9):
                pawn(c, x - 40 + (j % 3) * 30, y - 20 + (j // 3) * 26, 26, (200, 40, 40), (240, 240, 240), a)
    # crowd at the Invalides + muskets
    if S('invalides') - 0.2 < T < S('powder') + 3:
        a = int(255 * ramp(T, S('invalides'), 0.6))
        x0, y0 = LM['invalides']
        for j in range(40):
            ang = j * 2.4
            r = 120 + (j % 5) * 22
            pawn(c, x0 + math.cos(ang) * r, y0 + 30 + math.sin(ang) * r * 0.55, 20, CROWD_COAT[j % 5], (40, 60, 140) if j % 2 else None, a)
        if T > K['muskets']:
            for j in range(14):
                k = ramp(T, K['muskets'] + j * 0.05, 0.4)
                ang = j / 14 * 2 * math.pi
                x = x0 + math.cos(ang) * 60 * k
                y = y0 - 40 + math.sin(ang) * 40 * k - 40 * k
                c.save()
                c.translate(x, y)
                c.rotate(ang * 57)
                c.drawLine(-22, 0, 22, 0, paint((60, 40, 26), int(255 * k), stroke=5))
                c.restore()
    # arrow Invalides -> Bastille
    if T > K['powder_arrow'] - 0.2 and T < S('fortress'):
        draw_arrow(c, [LM['invalides'], (1500, 1560), (2100, 1150), (2560, 1150), (2720, 1185)], ramp(T, K['powder_arrow'] - 0.2, 1.6), (230, 60, 40), 16)
    if T > K['bastille_name'] - 0.5 and T < S('fortress'):
        b = LM['bastille']
        pulse = 0.5 + 0.5 * math.sin(T * 6)
        c.drawCircle(b[0], b[1], 70 + 10 * pulse, paint((230, 60, 40), 220, stroke=6))


def draw_arrow(c, pts, progress, color, width):
    if progress <= 0:
        return
    path = smooth(pts, closed=False)
    meas = skia.PathMeasure(path, False)
    L = meas.getLength()
    seg = skia.Path()
    meas.getSegment(0, L * progress, seg, True)
    c.drawPath(seg, paint((0, 0, 0), 90, stroke=width + 8))
    c.drawPath(seg, paint(color, 235, stroke=width))
    pos, tan = meas.getPosTan(L * progress)
    a = math.atan2(tan.y(), tan.x())
    hx, hy = pos.x(), pos.y()
    s = width * 2.6
    head = poly([(hx + math.cos(a) * s, hy + math.sin(a) * s), (hx + math.cos(a + 2.5) * s, hy + math.sin(a + 2.5) * s),
                 (hx + math.cos(a - 2.5) * s, hy + math.sin(a - 2.5) * s)])
    c.drawPath(head, paint(color, 245))


# ======================================================================= labels (screen space, anchored to world points)

def label(c, x, y, text, alpha=1.0, size=26, color=(255, 255, 255), bg=(18, 20, 22), accent=None):
    if alpha <= 0.01:
        return
    font = skia.Font(FB, size)
    tw = font.measureText(text)
    pad = size * 0.5
    r = skia.Rect.MakeLTRB(x - tw / 2 - pad, y - size * 0.95, x + tw / 2 + pad, y + size * 0.45)
    c.saveLayerAlpha(None, int(255 * alpha))
    c.drawRRect(skia.RRect.MakeRectXY(r, 8, 8), paint(bg, 225))
    if accent:
        c.drawRRect(skia.RRect.MakeRectXY(r, 8, 8), paint(accent, 230, stroke=2.5))
    c.drawTextBlob(skia.TextBlob.MakeFromString(text, font), x - tw / 2, y, paint(color))
    c.restore()


def place_label(c, pose, wx, wy, text, a, dy=-40, **kw):
    x, y = to_screen(pose, wx, wy)
    label(c, x, y + dy, text, a, **kw)


LABELS = {
    'city': [
        (lambda T: S('invalides'), lambda T: S('powder') + 1, LM['invalides'], 'Invalides', 0),
        (lambda T: S('invalides'), lambda T: S('fortress'), LM['hotel'], 'Hôtel de Ville', 0),
        (lambda T: K['muskets'], lambda T: S('powder'), (LM['invalides'][0], LM['invalides'][1] + 140), '~30.000 fucili', 0),
        (lambda T: K['camps'], lambda T: S('invalides') + 1, (560, 1660), 'Reggimenti stranieri', 0),
        (lambda T: K['bastille_name'] - 0.3, lambda T: S('fortress'), LM['bastille'], 'BASTIGLIA', 1),
        (lambda T: K['powder_arrow'], lambda T: S('fortress'), (2100, 1080), '250 barili di polvere', 0),
    ],
    'detail': [
        (lambda T: S('fortress') + 0.3, lambda T: S('crowd'), (1620, 680), 'Bastiglia · 8 torri, mura di 24 m', 1),
        (lambda T: K['moat'], lambda T: S('launay') + 2, (1620, 1080), 'Fossato', 0),
        (lambda T: K['defenders'], lambda T: S('crowd') + 2, (FX1 + 150, FY0 + 40), 'Invalidi (82)', 0),
        (lambda T: K['defenders'] + 1.2, lambda T: S('crowd') + 2, (FX0 + 110, FY0 + 170), 'Granatieri svizzeri (32)', 0),
        (lambda T: K['delegates'], lambda T: S('crowd'), (1215, 1000), 'Delegati del municipio', 0),
        (lambda T: S('crowd') + 0.4, lambda T: K['fire'], (900, 520), 'Rue Saint-Antoine', 0),
        (lambda T: K['thousand'] - 0.2, lambda T: K['invade'] + 1, (1500, 520), 'Folla armata · ~900', 2),
        (lambda T: K['climb'], lambda T: K['fall'] + 1.5, (1372, 610), 'Tetto della bottega', 0),
        (lambda T: K['chains'], lambda T: K['invade'] + 1.0, (1240, 800), 'Primo ponte levatoio', 1),
        (lambda T: K['invade'], lambda T: S('gardes'), (1225, 640), "Cortile dell'Avancée", 0),
        (lambda T: K['invade'] + 0.6, lambda T: S('gardes'), (1240, 990), 'Cortile del Governo', 0),
        (lambda T: K['hulin'] - 0.3, lambda T: S('enter'), (760, 700), 'Guardie Francesi · Hulin', 2),
        (lambda T: K['aim'], lambda T: K['lower'], (GATE[0] - 10, GATE[1] + 80), 'Portone principale', 1),
        (lambda T: K['threat'] - 0.2, lambda T: K['enter'] + 1, (POWDER[0], POWDER[1] - 40), '250 barili di polvere', 1),
        (lambda T: K['lower'], lambda T: S('enter') + 1, (1375, 960), 'Ponte principale', 0),
        (lambda T: K['seven'], lambda T: S('toll') + 1, (1770, 820), '7 prigionieri', 2),
    ],
    'france': [
        (lambda T: S('hook', 0.6), lambda T: K['camps'] - 0.6, PARIS_F, 'Parigi', 0),
        (lambda T: S('rien', 0.8), lambda T: E('rien'), VERSAILLES_F, 'Versailles', 0),
        (lambda T: S('rien', 1.4), lambda T: E('rien'), PARIS_F, 'Parigi', 0),
    ],
}
ACCENTS = {0: None, 1: (230, 60, 40), 2: (240, 190, 60)}


def draw_labels(c, mp, pose, T, alpha=1.0):
    for t0f, t1f, (wx, wy), text, kind in LABELS[mp]:
        t0, t1 = t0f(T), t1f(T)
        if t0 <= T <= t1:
            a = min(ramp(T, t0, 0.35), 1 - ramp(T, t1 - 0.35, 0.35)) * alpha
            place_label(c, pose, wx, wy, text, a, accent=ACCENTS[kind], color=(255, 210, 120) if kind == 2 else (255, 255, 255))


# ======================================================================= UI (screen space)

def panel(c, r, a=1.0, radius=14):
    c.drawRRect(skia.RRect.MakeRectXY(r, radius, radius), paint((14, 16, 18), int(225 * a)))
    c.drawRRect(skia.RRect.MakeRectXY(r, radius, radius), paint((255, 255, 255), int(40 * a), stroke=2))


CLOCK = [
    (0.0, 'Parigi'), (S('invalides'), 'mattina · Invalides'), (S('powder'), 'mattina'), (S('launay'), 'ore 10:30'),
    (cue('crowd', 'una'), 'ore 13:30'), (S('gardes'), 'ore 15:30'), (S('surrender'), 'ore 17:00'), (S('enter'), 'ore 17:30'),
    (S('toll'), 'sera'), (S('rien'), 'sera · Versailles'),
]


def draw_datebox(c, T):
    a = ramp(T, 0.6, 0.6)
    if a <= 0:
        return
    sub = [s for t, s in CLOCK if T >= t][-1]
    t_sw = [t for t, s in CLOCK if T >= t][-1]
    c.saveLayerAlpha(None, int(255 * a))
    r = skia.Rect.MakeXYWH(48, 44, 520, 124)
    panel(c, r)
    c.drawRect(skia.Rect.MakeXYWH(48, 44, 8, 124), paint((230, 60, 40)))
    c.drawTextBlob(skia.TextBlob.MakeFromString('14 LUGLIO 1789', skia.Font(FK, 54)), 78, 108, paint((255, 255, 255)))
    k = ramp(T, t_sw, 0.35)
    c.saveLayerAlpha(None, int(255 * k))
    c.drawTextBlob(skia.TextBlob.MakeFromString(sub, skia.Font(FB, 32)), 80 + 18 * (1 - k), 150, paint((255, 176, 70)))
    c.restore()
    c.restore()


def draw_inset(c, T, mp):
    a = ramp(T, K['camps'], 0.6) * (1 - ramp(T, S('rien') - 0.2, 0.4))
    if a <= 0.01:
        return
    c.saveLayerAlpha(None, int(255 * a))
    r = skia.Rect.MakeXYWH(W - 48 - 250, 44, 250, 250)
    panel(c, r)
    c.save()
    c.translate(r.left() + 12, r.top() + 8)
    c.scale(0.14, 0.14)
    c.translate(-150, -200)
    c.drawPath(poly(FRANCE), paint((126, 150, 96)))
    c.drawPath(poly(FRANCE), paint((240, 240, 240), stroke=12))
    pulse = 0.5 + 0.5 * math.sin(T * 5)
    c.drawCircle(*PARIS_F, 40 + 18 * pulse, paint((230, 60, 40), 120))
    c.drawCircle(*PARIS_F, 28, paint((230, 60, 40)))
    c.drawCircle(*PARIS_F, 28, paint((255, 255, 255), stroke=8))
    c.restore()
    c.drawTextBlob(skia.TextBlob.MakeFromString('FRANCIA', skia.Font(FK, 24)), r.left() + 16, r.bottom() - 16, paint((255, 255, 255)))
    c.drawTextBlob(skia.TextBlob.MakeFromString('• Parigi', skia.Font(FB, 22)), r.left() + 136, r.top() + 98, paint((255, 255, 255)))
    c.restore()


def draw_counters(c, T):
    a = ramp(T, K['towers'], 0.6) * (1 - ramp(T, S('rien') - 0.3, 0.4))
    if a <= 0.01:
        return
    c.saveLayerAlpha(None, int(255 * a))
    r = skia.Rect.MakeXYWH(W - 48 - 250, 312, 250, 222)
    panel(c, r)
    rows = [('ASSALITORI', f'~{crowd_count(T)}' if crowd_count(T) else '—', (255, 210, 120)),
            ('DIFENSORI', '114' if T > K['defenders'] - 0.2 else '—', (190, 205, 230)),
            ('CADUTI', str(fallen(T)) if T > K['fire'] else '0', (240, 90, 70))]
    for i, (k, v, colr) in enumerate(rows):
        y = r.top() + 50 + i * 66
        c.drawTextBlob(skia.TextBlob.MakeFromString(k, skia.Font(FB, 20)), r.left() + 20, y - 18, paint((200, 200, 200)))
        c.drawTextBlob(skia.TextBlob.MakeFromString(v, skia.Font(FK, 36)), r.left() + 20, y + 20, paint(colr))
    if T > K['one']:
        c.drawTextBlob(skia.TextBlob.MakeFromString('1 caduto in difesa', skia.Font(FB, 18)), r.left() + 120, r.top() + 182, paint((190, 205, 230)))
    c.restore()


def engraving(c, x, y, w, h, who, a):
    """Procedural sepia 'engraving' portrait card."""
    c.saveLayerAlpha(None, int(255 * a))
    c.drawRect(skia.Rect.MakeXYWH(x - 8, y - 8, w + 16, h + 70), paint((240, 232, 214)))
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), lin((x, y), (x, y + h), [(206, 188, 150), (170, 148, 112)]))
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(x, y, w, h))
    for k in range(60):
        c.drawLine(x - 50 + k * 9, y, x - 50 + k * 9 - 60, y + h, paint((120, 96, 66), 60, stroke=1.2))
    ink = (54, 40, 28)
    cx = x + w / 2
    # shoulders / coat
    c.drawPath(smooth([(cx - w * 0.48, y + h + 10, 's'), (cx - w * 0.42, y + h * 0.78), (cx - w * 0.2, y + h * 0.66), (cx + w * 0.2, y + h * 0.66),
                       (cx + w * 0.42, y + h * 0.78), (cx + w * 0.48, y + h + 10, 's')]), paint(ink))
    if who == 'louis':
        c.drawPath(poly([(cx - w * 0.36, y + h * 0.8), (cx + w * 0.3, y + h * 0.98), (cx + w * 0.26, y + h * 1.02), (cx - w * 0.38, y + h * 0.86)]), paint((60, 90, 170)))
        c.drawCircle(cx - w * 0.2, y + h * 0.88, 10, paint((236, 220, 160)))
    # jabot
    c.drawPath(smooth([(cx - 14, y + h * 0.66), (cx + 14, y + h * 0.66), (cx + 8, y + h * 0.86), (cx - 8, y + h * 0.86)]), paint((236, 228, 210)))
    # head
    c.drawOval(skia.Rect.MakeXYWH(cx - w * 0.17, y + h * 0.26, w * 0.34, h * 0.4), paint((222, 196, 160)))
    c.drawOval(skia.Rect.MakeXYWH(cx - w * 0.17, y + h * 0.26, w * 0.34, h * 0.4), paint(ink, stroke=2))
    for ex in (-1, 1):
        c.drawCircle(cx + ex * w * 0.065, y + h * 0.43, 3, paint(ink))
    c.drawLine(cx, y + h * 0.44, cx + 4, y + h * 0.52, paint(ink, stroke=2))
    c.drawLine(cx - 10, y + h * 0.58, cx + 10, y + h * 0.58, paint(ink, stroke=2))
    if who == 'hulin':
        c.drawPath(poly([(cx - w * 0.3, y + h * 0.3), (cx, y + h * 0.12), (cx + w * 0.3, y + h * 0.3), (cx + w * 0.2, y + h * 0.27), (cx - w * 0.2, y + h * 0.27)]), paint(ink))
        c.drawCircle(cx + w * 0.12, y + h * 0.22, 9, paint((60, 80, 170)))
        c.drawCircle(cx + w * 0.12, y + h * 0.22, 4, paint((200, 40, 40)))
    else:
        # powdered wig with side curls
        wig = (236, 232, 222)
        c.drawPath(smooth([(cx - w * 0.2, y + h * 0.42), (cx - w * 0.19, y + h * 0.26), (cx, y + h * 0.2), (cx + w * 0.19, y + h * 0.26),
                           (cx + w * 0.2, y + h * 0.42), (cx + w * 0.14, y + h * 0.3), (cx - w * 0.14, y + h * 0.3)]), paint(wig))
        for ex in (-1, 1):
            for k in range(2):
                c.drawOval(skia.Rect.MakeXYWH(cx + ex * w * 0.2 - 14, y + h * (0.42 + k * 0.07), 28, 18), paint(wig))
                c.drawOval(skia.Rect.MakeXYWH(cx + ex * w * 0.2 - 14, y + h * (0.42 + k * 0.07), 28, 18), paint(ink, 120, stroke=1.5))
    c.restore()
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), paint((90, 70, 50), stroke=3))
    c.restore()


CARDS = [
    ('launay', K['launay'] - 0.2, S('crowd') + 1.0, 'Bernard-René de Launay', 'governatore della Bastiglia'),
    ('hulin', K['hulin'] - 0.3, S('surrender'), 'Pierre-Augustin Hulin', 'Guardie Francesi'),
    ('launay', K['launay_dead'] - 0.3, E('toll'), 'de Launay', 'ucciso dopo la resa'),
    ('louis', S('rien', 1.0), K['revolution'] + 0.5, 'Luigi XVI', 'Re di Francia'),
]


def draw_cards(c, T):
    for who, t0, t1, name, role in CARDS:
        if not (t0 <= T <= t1):
            continue
        a = min(ramp(T, t0, 0.4), 1 - ramp(T, t1 - 0.4, 0.4))
        x = 60 - 60 * (1 - ramp(T, t0, 0.5))
        y = 200
        engraving(c, x, y, 250, 300, who, a)
        c.saveLayerAlpha(None, int(255 * a))
        f1, f2 = skia.Font(FB, 22), skia.Font(FB, 18)
        c.drawTextBlob(skia.TextBlob.MakeFromString(name, f1), x + 125 - f1.measureText(name) / 2, y + 332, paint((30, 24, 18)))
        c.drawTextBlob(skia.TextBlob.MakeFromString(role, f2), x + 125 - f2.measureText(role) / 2, y + 356, paint((120, 90, 60)))
        if 'ucciso' in role:
            c.drawRect(skia.Rect.MakeXYWH(x - 8, y - 8, 266, 370), paint((0, 0, 0), 70))
        c.restore()


def draw_diary(c, T):
    t0 = K['rien'] - 0.4
    if T < t0 or T > E('rien'):
        return
    a = min(ramp(T, t0, 0.5), 1 - ramp(T, E('rien') - 0.4, 0.4))
    c.saveLayerAlpha(None, int(255 * a))
    x, y, w, h = W / 2 + 120, 250, 520, 420
    c.save()
    c.rotate(-3, x + w / 2, y + h / 2)
    c.drawRect(skia.Rect.MakeXYWH(x + 10, y + 14, w, h), paint((0, 0, 0), 90, blur=10))
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), lin((x, y), (x, y + h), [(244, 234, 210), (226, 212, 180)]))
    for k in range(9):
        c.drawLine(x + 30, y + 90 + k * 36, x + w - 30, y + 90 + k * 36, paint((180, 170, 150), 150, stroke=1.5))
    f = skia.Font(FS, 34)
    c.drawTextBlob(skia.TextBlob.MakeFromString('Mardi 14', f), x + 40, y + 70, paint((70, 50, 40)))
    k = ramp(T, K['rien'] - 0.1, 0.8)
    fr = skia.Font(FS, 110)
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(x + 60, y + 120, 380 * k, 200))
    c.drawTextBlob(skia.TextBlob.MakeFromString('Rien.', fr), x + 90, y + 250, paint((40, 30, 60)))
    c.restore()
    c.restore()
    c.restore()


# ---------------------------------------------------------------- subtitles
def chunks():
    out = []
    for sid, seg in SEG.items():
        words = TIM[sid]['words']
        cur = []
        for w in words:
            cur.append(w)
            if len(cur) >= 7 or w['w'][-1] in '.,:;?!':
                out.append((seg['start'] + LEAD + cur[0]['s'], seg['start'] + LEAD + cur[-1]['e'] + 0.15, cur))
                cur = []
        if cur:
            out.append((seg['start'] + LEAD + cur[0]['s'], seg['start'] + LEAD + cur[-1]['e'] + 0.15, cur))
    return out


CHUNKS = chunks()


def disp(w):
    core = w.strip()
    key = core.lower().strip('.,:;?!')
    if key in CFG['display']:
        tail = core[len(core.rstrip('.,:;?!')):]
        return CFG['display'][key] + tail
    return core


def draw_subs(c, T):
    for i, (t0, t1, ws) in enumerate(CHUNKS):
        nxt = CHUNKS[i + 1][0] if i + 1 < len(CHUNKS) else t1
        if t0 - 0.05 <= T < max(t1, min(nxt, t1 + 0.6)):
            text = ' '.join(disp(w['w']) for w in ws)
            font = skia.Font(FB, 40)
            tw = font.measureText(text)
            if tw > 1500:
                font = skia.Font(FB, 40 * 1500 / tw)
                tw = font.measureText(text)
            r = skia.Rect.MakeLTRB(W / 2 - tw / 2 - 26, H - 132, W / 2 + tw / 2 + 26, H - 66)
            c.drawRRect(skia.RRect.MakeRectXY(r, 12, 12), paint((14, 16, 18), 215))
            c.drawTextBlob(skia.TextBlob.MakeFromString(text, font), W / 2 - tw / 2, H - 86, paint((255, 255, 255)))
            break


# ======================================================================= frame

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGN = (1 - 0.35 * np.clip(((XX - W / 2) / (W * 0.62)) ** 2 + ((YY - H / 2) / (H * 0.7)) ** 2, 0, 1.4))[..., None]


def draw_map(c, mp, pose, T):
    img, (mw, mh) = maps()[mp]
    r = R_IMG[mp]
    cx, cy, z = pose
    c.save()
    c.translate(W / 2, H / 2)
    c.scale(z, z)
    c.translate(-cx, -cy)
    c.save()
    c.scale(1 / r, 1 / r)
    c.drawImage(img, 0, 0, SAMP)
    c.restore()
    if mp == 'detail':
        draw_detail_units(c, T, pose)
    elif mp == 'city':
        draw_city_overlays(c, T, pose)
    elif mp == 'france':
        for (px, py), lab in ((PARIS_F, 1), (VERSAILLES_F, T > S('rien'))):
            if lab:
                c.drawCircle(px, py, 6 / max(z, 0.5) * 2, paint((230, 60, 40)))
                c.drawCircle(px, py, 6 / max(z, 0.5) * 2, paint((255, 255, 255), stroke=2.5 / max(z, 0.5) * 2))
    c.restore()


def frame(f):
    T = f / FPS
    mp, pose, xfade = cam_at(min(T, TOTAL - 0.01))
    s = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    c = s.getCanvas()
    c.clear(col(10, 12, 14))
    if xfade and xfade[2] < 1:
        old_map, old_pose, k = xfade
        draw_map(c, old_map, old_pose, T)
        c.saveLayerAlpha(None, int(255 * k))
        draw_map(c, mp, pose, T)
        c.restore()
        draw_labels(c, mp, pose, T, k)
    else:
        draw_map(c, mp, pose, T)
        draw_labels(c, mp, pose, T)
    img = s.toarray()[..., :3].astype(np.float32) / 255
    img = img * VIGN
    # warm, slightly crushed grade
    img = np.clip((img - 0.5) * 1.06 + 0.5, 0, 1) * np.array([1.03, 1.0, 0.95], np.float32)
    if T < 0.5:
        img *= T / 0.5
    if T > TOTAL - 1.0:
        img *= max(0, (TOTAL - T) / 1.0)
    out = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    rgba = np.dstack([out, np.full((H, W, 1), 255, np.uint8)])
    s2 = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    c2 = s2.getCanvas()
    c2.drawImage(skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType), 0, 0)
    if T < TOTAL - 0.9:
        draw_datebox(c2, T)
        draw_inset(c2, T, mp)
        draw_counters(c2, T)
        draw_cards(c2, T)
        draw_diary(c2, T)
        draw_subs(c2, T)
    return s2.toarray()[..., :3]


# ======================================================================= audio

SR = 48000


def make_audio(path):
    from scipy.signal import butter, sosfilt, resample_poly
    import soundfile as sf
    rng = np.random.default_rng(1789)
    n = int(TOTAL * SR)
    music = np.zeros((n, 2))
    sfx = np.zeros((n, 2))
    voice = np.zeros(n)

    def F(x, kind, f, order=2):
        return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x)

    def add(buf, sig, at, g=1.0, pan=0.5):
        i = int(at * SR)
        if i >= n or i < 0:
            return
        sig = sig[:n - i]
        if buf.ndim == 1:
            buf[i:i + len(sig)] += sig * g
        else:
            buf[i:i + len(sig), 0] += sig * g * math.sqrt(1 - pan)
            buf[i:i + len(sig), 1] += sig * g * math.sqrt(pan)

    for sid, seg in SEG.items():
        y, sr = sf.read(os.path.join(HERE, 'audio', sid + '.wav'))
        add(voice, resample_poly(y, SR, sr), seg['start'] + LEAD)

    ts = np.arange(n) / SR
    # tension score: low string drone in D minor with slow swell + pulse that quickens in the battle
    intensity = np.interp(ts, [0, S('fortress'), K['grow'], K['fire'], S('gardes'), K['cede'], S('enter'), S('toll'), S('rien'), TOTAL],
                          [0.35, 0.45, 0.6, 0.9, 1.0, 1.0, 0.7, 0.45, 0.35, 0.0])
    drone = np.zeros(n)
    for f, a in ((73.42, 0.5), (73.8, 0.4), (110.0, 0.25), (146.8, 0.15), (87.3, 0.18)):
        ph = 2 * np.pi * f * ts
        drone += a * (2 * ((ph / (2 * np.pi)) % 1) - 1)
    drone = F(drone, 'lowpass', 500) * (0.75 + 0.25 * np.sin(2 * np.pi * ts / 6.0) ** 2)
    music[:, 0] += drone * 0.12 * intensity
    music[:, 1] += drone * 0.12 * intensity
    # high tremolo strings in the battle
    trem = sum(np.sin(2 * np.pi * f * ts) for f in (587.3, 698.5, 880.0)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 9 * ts)))
    trem = F(trem, 'lowpass', 3000) * np.clip((intensity - 0.6) / 0.4, 0, 1)
    music[:, 0] += trem * 0.012
    music[:, 1] += trem * 0.012
    # war drum pulse
    beat = 60 / 96
    tb = 0.0
    while tb < TOTAL - 1:
        it = float(np.interp(tb, ts[::480], intensity[::480]))
        if it > 0.4:
            L = int(0.35 * SR)
            tt = np.arange(L) / SR
            kick = np.sin(2 * np.pi * (55 * tt - 20 * tt * tt)) * np.exp(-tt / 0.18)
            add(music, kick, tb, 0.35 * it)
            if it > 0.85:
                sn = F(rng.normal(0, 1, int(0.12 * SR)), 'bandpass', [1500, 7000]) * np.exp(-np.arange(int(0.12 * SR)) / SR / 0.03)
                add(music, sn, tb + beat / 2, 0.16 * it, 0.55)
        tb += beat

    def boom(dur=3.0, f=44):
        L = int(dur * SR)
        tt = np.arange(L) / SR
        b = np.sin(2 * np.pi * (f * tt - 5 * tt * tt)) * np.exp(-tt / 0.8)
        b += F(rng.normal(0, 1, L), 'lowpass', 250) * np.exp(-tt / 0.35) * 0.7
        return b

    def musket():
        L = int(0.6 * SR)
        tt = np.arange(L) / SR
        crack = F(rng.normal(0, 1, L), 'highpass', 800) * np.exp(-tt / 0.012)
        body = F(rng.normal(0, 1, L), 'lowpass', 600) * np.exp(-tt / 0.12)
        return crack * 0.9 + body * 0.8

    def cannon():
        L = int(2.5 * SR)
        tt = np.arange(L) / SR
        return F(rng.normal(0, 1, L), 'lowpass', 300) * np.exp(-tt / 0.5) * 1.6 + np.sin(2 * np.pi * 38 * tt) * np.exp(-tt / 0.6)

    def bed(dur, lo, hi, g, fade=0.8):
        L = int(dur * SR)
        x = F(rng.normal(0, 1, L), 'bandpass', [lo, hi])
        tt = np.arange(L) / SR
        e = np.minimum(1, tt / fade) * np.minimum(1, (dur - tt) / fade)
        return x * e * g

    # stings at key beats
    for t0, g in ((S('hook'), 0.5), (S('fortress'), 0.45), (K['fall'], 0.55), (K['gardes'], 0.45), (K['cede'], 0.5), (S('toll'), 0.4),
                  (K['rien'], 0.45), (K['revolution'], 0.6)):
        add(sfx, boom(), t0, g)
    # map-change whooshes
    for t0 in (K['camps'] - 0.6, S('fortress'), S('rien')):
        L = int(0.7 * SR)
        add(sfx, F(rng.normal(0, 1, L), 'bandpass', [300, 5000]) * np.sin(np.pi * np.arange(L) / L) ** 2, t0 - 0.3, 0.25, 0.4)
    # tocsin bells in the hook
    for k in range(5):
        L = int(2.4 * SR)
        tt = np.arange(L) / SR
        bell = sum(np.sin(2 * np.pi * f * tt) * a for f, a in ((392, 1), (783.5, 0.5), (980, 0.3), (1176, 0.2))) * np.exp(-tt / 1.0)
        add(sfx, bell, S('hook', 1.0 + k * 1.9), 0.05, 0.3 + 0.1 * k)
    # crowd beds
    add(sfx, bed(S('powder') - S('invalides') + 1, 200, 1400, 0.05), S('invalides'))
    for t0, t1, g in ((S('launay'), K['invade'], 0.05), (K['invade'], K['cede'], 0.09), (K['lower'], S('toll') + 2, 0.12)):
        add(sfx, bed(t1 - t0, 180, 1600, g), t0)
    for t0 in (K['invade'], K['lower'] + 0.6):
        add(sfx, bed(3.0, 300, 2500, 0.18, fade=0.3), t0, 1.0)          # roar
    # gunfire synced with the flashes
    for t0, (x, y), big in SHOTS:
        add(sfx, cannon() if big else musket(), t0, 0.25 if big else 0.12, 0.6)
    for t0, (x, y) in ATTACK_SHOTS:
        add(sfx, musket(), t0, 0.09, 0.35)
    for t0 in GARDE_CANNON:
        add(sfx, cannon(), t0, 0.35, 0.3)
    # chains + falling bridge + lowering bridge
    for k in range(6):
        L = int(0.25 * SR)
        tt = np.arange(L) / SR
        clank = (np.sin(2 * np.pi * rng.uniform(1800, 3200) * tt) + 0.6 * np.sin(2 * np.pi * rng.uniform(4000, 6000) * tt)) * np.exp(-tt / 0.06)
        add(sfx, clank, K['chains'] + k * 0.18, 0.08)
    add(sfx, boom(2.0, 60), K['fall'], 0.35)
    L = int(1.6 * SR)
    tt = np.arange(L) / SR
    creak = np.sin(2 * np.pi * (180 + 40 * np.sin(2 * np.pi * 3 * tt)) * tt) * F(rng.normal(0, 1, L), 'lowpass', 200) * 2
    add(sfx, creak * np.sin(np.pi * tt / tt[-1]), K['lower'], 0.15)
    # quill writing "Rien"
    add(sfx, bed(1.0, 3000, 9000, 0.05, 0.1), K['rien'] - 0.1, 1.0, 0.6)

    # mix
    env = F(np.abs(voice), 'lowpass', 6, 1)
    duck = 1 - 0.5 * np.clip(env / (env.max() * 0.18 + 1e-9), 0, 1)
    music *= duck[:, None]
    sfx *= (1 - 0.3 * np.clip(env / (env.max() * 0.18 + 1e-9), 0, 1))[:, None]
    fade = np.ones(n)
    fo = int(1.2 * SR)
    fade[-fo:] = np.linspace(1, 0, fo)
    v = voice / (np.sqrt(np.mean(voice[voice != 0] ** 2)) + 1e-9) * 0.15
    mix = (music + sfx) * fade[:, None]
    mix[:, 0] += v
    mix[:, 1] += v
    mix = 0.95 * np.tanh(mix / 0.95)
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2)
        wv.setsampwidth(2)
        wv.setframerate(SR)
        wv.writeframes((mix * 32767).astype(np.int16).tobytes())


# ======================================================================= main

def render_range(args):
    a, b, path = args
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    for f in range(a, b):
        ff.stdin.write(np.ascontiguousarray(frame(f)).tobytes())
        if f % 150 == 0:
            print('frame', f, flush=True)
    ff.stdin.close()
    ff.wait()
    return path


def main():
    mode = sys.argv[1]
    if mode == 'preview':
        os.makedirs(os.path.join(HERE, 'preview'), exist_ok=True)
        for sec in sys.argv[2].split(','):
            f = int(float(sec) * FPS)
            cv2.imwrite(os.path.join(HERE, 'preview', f't{float(sec):06.1f}.png'), cv2.cvtColor(frame(f), cv2.COLOR_RGB2BGR))
            print('ok', sec, flush=True)
    elif mode == 'times':
        for k, v in sorted(K.items(), key=lambda kv: kv[1]):
            print(f'{v:7.2f}  {k}')
        print('TOTAL', TOTAL)
    elif mode == 'audio':
        make_audio(os.path.join(HERE, 'mix.wav'))
    elif mode == 'render':
        out = os.path.abspath(sys.argv[2])
        jobs = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 4
        tmp = os.path.join(HERE, '_parts')
        os.makedirs(tmp, exist_ok=True)
        step = math.ceil(NFR / jobs)
        ranges = [(i, min(NFR, i + step), os.path.join(tmp, f'p{k}.mp4')) for k, i in enumerate(range(0, NFR, step))]
        from multiprocessing import Pool
        with Pool(len(ranges)) as pool:
            parts = pool.map(render_range, ranges)
        with open(os.path.join(tmp, 'list.txt'), 'w') as fh:
            fh.writelines(f"file '{p}'\n" for p in parts)
        wav = os.path.join(tmp, 'mix.wav')
        make_audio(wav)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(tmp, 'list.txt'), '-i', wav, '-map', '0:v', '-map', '1:a',
                        '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                        '-movflags', '+faststart', out], check=True)
        print('done', out, f'{TOTAL:.1f}s')


if __name__ == '__main__':
    main()
