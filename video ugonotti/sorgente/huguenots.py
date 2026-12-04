#!/usr/bin/env python3
"""The Huguenots and the Edict of Fontainebleau: animated strategic-map video (1920x1080, 30 fps).

  python3 huguenots.py times
  python3 huguenots.py preview 10,40,80
  python3 huguenots.py render ../huguenots_fontainebleau.mp4 [--jobs 4]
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

from kit import col, paint, lin, poly, smooth, glow, fbm, mix, lerp

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1920, 1080, 30
LEAD, TAIL = 0.15, 0.45
CFG = json.load(open(os.path.join(HERE, 'script.json'), encoding='utf-8'))
TIM = json.load(open(os.path.join(HERE, 'timings.json'), encoding='utf-8'))
FB = skia.Typeface.MakeFromFile('/usr/share/fonts/opentype/inter/Inter-Bold.otf')
FK = skia.Typeface.MakeFromFile('/usr/share/fonts/opentype/inter/Inter-Black.otf')
FS = skia.Typeface.MakeFromFile('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf') or FB
FSB = skia.Typeface.MakeFromFile('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf') or FB
SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)

SEG = {}
_t = 0.0
for sh in CFG['shots']:
    d = LEAD + TIM[sh['id']]['duration'] + TAIL
    SEG[sh['id']] = dict(start=_t, dur=d)
    _t += d
TOTAL = _t + 1.2
NFR = int(TOTAL * FPS)


def cue(seg, word, n=1):
    k = 0
    for w in TIM[seg]['words']:
        if w['w'].lower().strip('.,:;?!').startswith(word.lower()):
            k += 1
            if k == n:
                return SEG[seg]['start'] + LEAD + w['s']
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


def window(T, t0, t1, d=0.4):
    return min(ramp(T, t0, d), 1 - ramp(T, t1 - d, d))


# ======================================================================= geography (lon/lat -> world)
LON0, LAT0, KX, KY = -11.0, 61.0, 110.0, 160.0
WW, WH = int(33 * KX), int(26 * KY)


def P(lon, lat):
    return ((lon - LON0) * KX, (LAT0 - lat) * KY)


def PL(pts):
    return [P(*p) for p in pts]


CONTINENT = [(-5.6, 36), (-6, 36.8), (-8.9, 37), (-9.5, 38.7), (-8.8, 41), (-9.3, 42), (-9, 43.2), (-1.8, 43.4), (-1.2, 44.6), (-1.2, 45.6), (-1.2, 46.2),
             (-2.2, 47.0), (-2.5, 47.3), (-4.3, 47.8), (-4.7, 48.4), (-3, 48.8), (-1.5, 48.7), (-1.6, 49.65), (-1.2, 49.4), (0.1, 49.5), (1.6, 50.2),
             (1.6, 50.9), (2.5, 51.1), (3.5, 51.4), (4.0, 51.9), (4.6, 52.5), (4.8, 53.0), (6.0, 53.45), (7.0, 53.6), (8.5, 53.6), (9.0, 54.0),
             (8.6, 55.5), (8.2, 56.8), (10.5, 57.7), (10.3, 56.5), (10.9, 54.4), (12.0, 54.2), (14.0, 54.0), (18.0, 54.8), (23, 54.8), (23, 41.5),
             (19.5, 41.8), (17.5, 43.0), (15.5, 44.0), (14.5, 45.3), (13.6, 45.7), (12.3, 45.3), (12.3, 44.2), (14.0, 42.6), (16.0, 41.4),
             (18.4, 40.6), (18.5, 40.1), (17.2, 40.4), (16.5, 39.7), (17.1, 39.0), (16.6, 38.4), (16.1, 38), (15.7, 38.2), (15.6, 40.0),
             (14.2, 40.8), (12.2, 41.7), (10.5, 42.9), (10.2, 43.9), (8.8, 44.4), (7.5, 43.8), (7.0, 43.5), (6.0, 43.1), (5.4, 43.3),
             (4.8, 43.4), (4.0, 43.5), (3.0, 43.2), (3.2, 42.4), (3.2, 41.9), (0.9, 41.1), (-0.3, 40), (0.2, 39.5), (-0.5, 38.3), (-2, 36.8),
             (-4, 36.7)]
BRITAIN = [(-5.7, 50.0), (-3.5, 50.3), (-1, 50.7), (1.4, 51.2), (1.7, 52.7), (0.3, 53.4), (-0.2, 54.1), (-1.6, 55.6), (-2.1, 57.1), (-1.8, 57.6),
           (-3.8, 57.7), (-3.0, 58.6), (-5.0, 58.6), (-6.2, 57.5), (-5.6, 56.3), (-4.9, 55.0), (-3.1, 54.9), (-3.4, 53.4), (-4.6, 53.3),
           (-4.2, 52.3), (-5.2, 51.8), (-3.2, 51.4), (-4.2, 51.2)]
IRELAND = [(-6.0, 52.2), (-6.2, 53.9), (-5.6, 54.6), (-7.3, 55.3), (-8.5, 54.5), (-10.0, 54.2), (-9.5, 53.3), (-10.2, 51.9), (-9.5, 51.5), (-8.0, 51.8)]
CORSICA = [(9.4, 43.0), (9.5, 42.1), (9.2, 41.4), (8.6, 41.9), (8.7, 42.6)]
SARDINIA = [(9.6, 41.2), (9.8, 39.8), (9.0, 39.0), (8.4, 39.2), (8.2, 40.9)]
SICILY = [(15.6, 38.3), (15.1, 36.7), (12.4, 37.8), (13.4, 38.2)]
SCANDI = [(11.0, 58.9), (12.0, 56.0), (14.2, 55.4), (16.5, 56.5), (18.8, 59.5), (23, 60.5), (23, 62), (5, 62), (5.0, 60.0), (6.0, 58.2), (8.0, 58.0)]
FRANCE = [(-1.8, 43.4), (-1.2, 44.6), (-1.2, 45.6), (-1.2, 46.2), (-2.2, 47.0), (-2.5, 47.3), (-4.3, 47.8), (-4.7, 48.4), (-3, 48.8), (-1.5, 48.7),
          (-1.6, 49.65), (-1.2, 49.4), (0.1, 49.5), (1.6, 50.2), (1.6, 50.9), (2.5, 51.1), (3.0, 50.7), (4.0, 50.3), (4.8, 50.1), (5.8, 49.5),
          (6.5, 49.4), (8.2, 49.0), (7.6, 47.6), (6.8, 47.3), (6.1, 46.2), (6.9, 45.5), (7.0, 44.5), (7.2, 43.7), (7.0, 43.5), (6.0, 43.1),
          (5.4, 43.3), (4.8, 43.4), (4.0, 43.5), (3.0, 43.2), (3.2, 42.4), (2.0, 42.4), (0.5, 42.8), (-1.0, 43.0)]
SWISS = [(6.1, 46.2), (6.8, 47.3), (7.6, 47.6), (9.5, 47.6), (10.4, 46.9), (9.0, 45.9), (7.0, 45.9)]
DUTCH = [(3.4, 51.3), (4.0, 51.9), (4.6, 52.5), (4.8, 53.0), (6.0, 53.45), (7.2, 53.3), (7.0, 52.2), (6.2, 51.8), (5.9, 51.0), (4.5, 51.3)]
BRANDENBURG = [(11.3, 53.1), (12.5, 53.4), (14.4, 53.3), (14.7, 52.0), (13.5, 51.4), (11.6, 52.0)]
ENGLAND = [(-5.7, 50.0), (-3.5, 50.3), (-1, 50.7), (1.4, 51.2), (1.7, 52.7), (0.3, 53.4), (-0.2, 54.1), (-1.6, 55.6), (-3.1, 54.9), (-3.4, 53.4),
           (-4.6, 53.3), (-4.2, 52.3), (-5.2, 51.8), (-3.2, 51.4), (-4.2, 51.2)]

CITY = dict(paris=(2.35, 48.86), fontainebleau=(2.70, 48.40), larochelle=(-1.15, 46.16), nimes=(4.36, 43.84), montauban=(1.35, 44.02),
            poitiers=(0.34, 46.58), grenoble=(5.72, 45.19), geneva=(6.14, 46.20), amsterdam=(4.90, 52.37), london=(-0.13, 51.51),
            berlin=(13.40, 52.52), potsdam=(13.06, 52.39), nantes=(-1.55, 47.22), marseille=(5.37, 43.30), alais=(4.08, 44.13))
# Huguenot heartlands (lon, lat, rx, ry in degrees)
REGIONS = [((-0.7, 46.1), 1.1, 0.75, 'Poitou · La Rochelle'), ((3.8, 44.1), 1.2, 0.6, 'Cévennes · Languedoc'), ((5.5, 44.9), 0.6, 0.55, 'Dauphiné'),
           ((1.4, 44.1), 0.55, 0.4, 'Montauban'), ((-0.5, 43.3), 0.6, 0.3, 'Béarn'), ((0.6, 49.2), 0.6, 0.35, 'Normandy')]
HAVENS = [('amsterdam', 'Dutch Republic', '~50,000'), ('london', 'England', '~50,000'), ('geneva', 'Switzerland', '~20,000'),
          ('berlin', 'Brandenburg', '~20,000')]

K = dict(
    sign=cue('hook', 'signs'), million=cue('hook', 'million'), crime=cue('hook', 'crime'),
    huguenots=cue('nantes', 'Huguenots'), nantes=cue('nantes', 'Edict'), henri=cue('nantes', 'Henri'), temples=cue('nantes', 'temples'),
    towns=cue('nantes', 'fortified'),
    crescent=cue('where', 'crescent'), rochelle=cue('where', 'La'), poitou=cue('where', 'Poitou'), cevennes=cue('where', 'Cév'),
    languedoc=cue('where', 'Languedoc'), dauphine=cue('where', 'Dauphin'),
    louis=S('louis'), faith=cue('louis', 'faith'), screws=cue('louis', 'tightens'),
    dragon=cue('dragoons', 'dragonnades'), billeted=cue('dragoons', 'billeted'), converts=cue('dragoons', 'converts'),
    villages=S('converts'), told=cue('converts', 'told'), why=cue('converts', 'why'),
    revokes=cue('edict', 'revokes'), demolish=cue('edict', 'demolished'), pastors=cue('edict', 'Pastors'), children=cue('edict', 'Children'),
    forbidden=cue('edict', 'forbidden'), galleys=cue('edict', 'galleys'),
    leave=S('flight'), night=cue('flight', 'night'), escape=cue('flight', 'escape'),
    dutch=cue('havens', 'Dutch'), england=cue('havens', 'England'), swiss=cue('havens', 'Switzerland'), german=cue('havens', 'German'),
    potsdam=cue('havens', 'Potsdam'),
    weavers=cue('cost', 'weavers'), berlin=cue('cost', 'Berlin'),
    chained=cue('galleys', 'chained'), camisards=cue('galleys', 'Camisards'),
    tolerance=S('tolerance'), y1787=cue('tolerance', 'seventeen'), refugee0=S('refugee'), word=cue('refugee', 'word'), refugee=cue('refugee', 'Refugee'),
)


# ======================================================================= map image
def surface(w, h):
    return skia.Surface.MakeRaster(skia.ImageInfo.Make(int(w), int(h), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))


def terrain(w, h, seed, base, hi, lo, scale=1.0):
    s = 4
    hgt = fbm(h // s, w // s, 6, 90 * scale, seed)
    hgt = cv2.GaussianBlur(hgt, (0, 0), 1.2)
    gx, gy = np.gradient(hgt, axis=1), np.gradient(hgt, axis=0)
    k = np.clip(0.5 + (-gx * 0.7 - gy * 0.7) * 60, 0, 1)[..., None]
    rgb = np.array(lo, np.float32) * (1 - k) + np.array(hi, np.float32) * k
    rgb = rgb * 0.55 + np.array(base, np.float32) * 0.45
    cont = np.abs(((hgt * 22) % 1.0) - 0.5) < 0.035
    rgb[cont] *= 0.88
    rgb = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_CUBIC)
    return np.clip(rgb, 0, 255).astype(np.uint8)


def img_from_rgb(rgb):
    a = np.dstack([rgb, np.full(rgb.shape[:2] + (1,), 255, np.uint8)])
    return skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType)


R_IMG = 0.75
MAPIMG = []


def build_map():
    r = R_IMG
    s = surface(WW * r, WH * r)
    c = s.getCanvas()
    sea = np.zeros((int(WH * r), int(WW * r), 3), np.uint8)
    n = cv2.resize(fbm(int(WH * r) // 8, int(WW * r) // 8, 4, 30, 2), (int(WW * r), int(WH * r)))
    sea[..., 0] = 34 + n * 14
    sea[..., 1] = 70 + n * 18
    sea[..., 2] = 110 + n * 22
    c.drawImage(img_from_rgb(sea), 0, 0)
    c.scale(r, r)
    land = img_from_rgb(terrain(int(WW * r), int(WH * r), 3, (132, 134, 104), (170, 170, 136), (92, 96, 76), 1.3))
    green = img_from_rgb(terrain(int(WW * r), int(WH * r), 5, (118, 140, 84), (168, 180, 118), (70, 92, 52), 1.3))
    for pts, img in ((CONTINENT, land), (BRITAIN, land), (IRELAND, land), (CORSICA, land), (SARDINIA, land), (SICILY, land), (SCANDI, land),
                     (FRANCE, green)):
        path = poly(PL(pts))
        c.drawPath(shifted_path(path, 10, 14), paint((10, 20, 30), 70))
        c.save()
        c.clipPath(path, doAntiAlias=True)
        c.scale(1 / r, 1 / r)
        c.drawImage(img, 0, 0)
        c.restore()
        c.drawPath(path, paint((230, 236, 240), 70, stroke=3))
    # neighbour borders (dashed)
    dp = paint((60, 50, 40), 150, stroke=4)
    dp.setPathEffect(skia.DashPathEffect.Make([18, 12], 0))
    for pts in (SWISS, DUTCH, BRANDENBURG):
        c.drawPath(poly(PL(pts)), dp)
    c.drawPath(poly(PL(FRANCE)), paint((40, 40, 30), 200, stroke=7))
    # rivers (Loire, Rhône, Seine, Rhine) for texture
    rp = paint((80, 130, 170), 200, stroke=5)
    for riv in ([(-2.1, 47.3), (0.7, 47.4), (2.4, 47.8), (3.1, 46.8), (4.0, 45.6)], [(4.8, 43.4), (4.8, 44.9), (4.85, 45.75), (5.9, 46.2)],
                [(0.2, 49.45), (1.6, 49.1), (2.35, 48.86), (3.4, 48.5), (4.4, 47.9)], [(7.6, 47.6), (7.8, 48.6), (8.4, 49.5), (7.6, 50.4), (6.6, 51.5), (5.9, 51.9)]):
        c.drawPath(smooth(PL(riv), closed=False), rp)
    return s.makeImageSnapshot()


def shifted_path(path, dx, dy):
    p = skia.Path(path)
    p.offset(dx, dy)
    return p


def mapimg():
    if not MAPIMG:
        MAPIMG.append(build_map())
    return MAPIMG[0]


# ======================================================================= camera
def view(lon, lat, z):
    x, y = P(lon, lat)
    return (x, y, z)


CAMS = [
    (0.0, view(2.7, 48.4, 0.55), 0.1),
    (S('hook', 0.3), view(2.7, 48.5, 1.25), 4.0),
    (K['huguenots'] - 0.3, view(2.5, 46.6, 0.5), 2.2),
    (S('where'), view(1.8, 45.4, 0.62), 2.0),
    (S('dragoons'), view(-0.4, 46.3, 1.05), 2.4),
    (S('converts'), view(0.8, 45.6, 0.62), 2.0),
    (S('edict'), view(2.4, 46.6, 0.48), 2.0),
    (S('flight'), view(4.5, 48.6, 0.36), 2.6),
    (S('havens'), view(5.5, 49.8, 0.33), 2.4),
    (K['potsdam'] - 0.6, view(11.5, 52.0, 0.7), 2.0),
    (K['weavers'] + 1.2, view(12.8, 52.4, 1.1), 2.4),
    (S('galleys'), view(4.6, 43.9, 0.95), 2.2),
    (S('tolerance'), view(2.5, 47.2, 0.5), 2.4),
    (S('refugee'), view(-1.0, 51.5, 0.62), 2.5),
]


def cam_at(T):
    idx = max(i for i, k in enumerate(CAMS) if k[0] <= T)
    t0, (x, y, z), mv = CAMS[idx]
    if idx == 0:
        return (x, y, z)
    px, py, pz = CAMS[idx - 1][1]
    u = ease((T - t0) / mv)
    drift = 1 + 0.03 * min(1, (T - t0) / 8)
    return (lerp(px, x, u), lerp(py, y, u), math.exp(lerp(math.log(pz), math.log(z), u)) * drift)


def to_screen(pose, x, y):
    cx, cy, z = pose
    return (W / 2 + (x - cx) * z, H / 2 + (y - cy) * z)


# ======================================================================= world overlays
HUG = (70, 110, 210)        # Huguenot blue
RED = (210, 50, 40)


def draw_arrow(c, pts, progress, color, width, alpha=235, dash=False, t=0.0):
    if progress <= 0:
        return None
    path = smooth(pts, closed=False)
    meas = skia.PathMeasure(path, False)
    L = meas.getLength()
    seg = skia.Path()
    meas.getSegment(0, L * min(progress, 1.0), seg, True)
    c.drawPath(seg, paint((0, 0, 0), int(alpha * 0.35), stroke=width + 8))
    p = paint(color, alpha, stroke=width)
    if dash:
        p.setPathEffect(skia.DashPathEffect.Make([width * 2.2, width * 1.4], -t * 60))
    c.drawPath(seg, p)
    pos, tan = meas.getPosTan(L * min(progress, 1.0))
    a = math.atan2(tan.y(), tan.x())
    hx, hy = pos.x(), pos.y()
    s = width * 2.8
    c.drawPath(poly([(hx + math.cos(a) * s, hy + math.sin(a) * s), (hx + math.cos(a + 2.5) * s, hy + math.sin(a + 2.5) * s),
                     (hx + math.cos(a - 2.5) * s, hy + math.sin(a - 2.5) * s)]), paint(color, alpha))
    return meas, L


def pawn(c, x, y, s, coat, hat=None, alpha=255):
    c.drawOval(skia.Rect.MakeLTRB(x - s * 0.55, y - s * 0.18, x + s * 0.55, y + s * 0.22), paint((0, 0, 0), int(alpha * 0.35)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x - s * 0.33, y - s * 1.1, x + s * 0.33, y), s * 0.25, s * 0.25), paint(coat, alpha))
    c.drawCircle(x, y - s * 1.3, s * 0.27, paint((232, 196, 160), alpha))
    if hat:
        c.drawRect(skia.Rect.MakeLTRB(x - s * 0.36, y - s * 1.6, x + s * 0.36, y - s * 1.45), paint(hat, alpha))


def rider(c, x, y, s, coat, alpha=255, ph=0.0):
    """Dragoon on horseback (tiny)."""
    c.drawOval(skia.Rect.MakeLTRB(x - s * 0.9, y - s * 0.15, x + s * 0.9, y + s * 0.2), paint((0, 0, 0), int(alpha * 0.35)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x - s * 0.8, y - s * 0.9, x + s * 0.6, y - s * 0.45), s * 0.2, s * 0.2), paint((70, 46, 30), alpha))
    c.drawPath(poly([(x + s * 0.45, y - s * 0.85), (x + s * 0.95, y - s * 1.2), (x + s * 1.05, y - s * 1.0), (x + s * 0.6, y - s * 0.6)]), paint((70, 46, 30), alpha))
    for k, lx in enumerate((-0.65, -0.4, 0.25, 0.45)):
        sw = math.sin(ph + k * 1.6) * s * 0.12
        c.drawLine(x + lx * s, y - s * 0.5, x + lx * s + sw, y, paint((60, 40, 26), alpha, stroke=max(1, s * 0.12)))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x - s * 0.22, y - s * 1.55, x + s * 0.22, y - s * 0.8), s * 0.1, s * 0.1), paint(coat, alpha))
    c.drawCircle(x, y - s * 1.7, s * 0.18, paint((232, 196, 160), alpha))
    c.drawRect(skia.Rect.MakeLTRB(x - s * 0.25, y - s * 1.95, x + s * 0.25, y - s * 1.82), paint((30, 30, 30), alpha))


def temple(c, x, y, s, alpha, ruined=0.0):
    col_ = (236, 230, 214)
    if ruined < 1:
        a = int(alpha * (1 - ruined))
        c.drawRect(skia.Rect.MakeLTRB(x - s, y - s * 0.9, x + s, y), paint(col_, a))
        c.drawPath(poly([(x - s * 1.15, y - s * 0.9), (x, y - s * 1.6), (x + s * 1.15, y - s * 0.9)]), paint(col_, a))
        c.drawRect(skia.Rect.MakeLTRB(x - s * 0.25, y - s * 0.55, x + s * 0.25, y), paint((70, 60, 50), a))
        c.drawRect(skia.Rect.MakeLTRB(x - s, y - s * 0.9, x + s, y), paint((60, 50, 40), a, stroke=2))
    if ruined > 0:
        a = int(alpha * ruined)
        for k in range(6):
            c.drawRect(skia.Rect.MakeXYWH(x - s + k * s * 0.33, y - s * 0.25 - (k % 2) * s * 0.18, s * 0.3, s * 0.22), paint((170, 160, 140), a))


# temple sites (lon, lat)
TEMPLES = [(-1.15, 46.16), (-0.4, 46.4), (0.34, 46.58), (-0.9, 45.7), (4.36, 43.84), (3.6, 44.3), (4.08, 44.13), (3.2, 43.9), (5.72, 45.19),
           (5.2, 44.6), (1.35, 44.02), (-0.4, 43.3), (0.8, 49.1), (2.3, 48.9)]
RNG = np.random.default_rng(1685)
DRAGOONS = [dict(p=(RNG.uniform(-1.5, 0.6), RNG.uniform(45.6, 46.8)), ph=RNG.uniform(0, 6), d=RNG.uniform(0, 1.2)) for _ in range(14)]
HOUSES = [dict(p=(RNG.uniform(-1.6, 0.8), RNG.uniform(45.5, 46.9)), conv=RNG.uniform(0, 1)) for _ in range(40)]

ROUTES = {
    'amsterdam': [(-1.15, 46.16), (0.5, 48.5), (2.8, 50.2), (4.9, 52.37)],
    'london': [(-1.15, 46.16), (-2.3, 47.9), (-1.5, 49.8), (-0.13, 51.51)],
    'geneva': [(4.36, 43.84), (5.0, 44.9), (6.14, 46.2)],
    'berlin': [(5.72, 45.19), (7.6, 47.7), (10.5, 50.5), (13.4, 52.52)],
}
FLOW = [(k, RNG.uniform(0, 1)) for k in ROUTES for _ in range(16)]


def fled(T):
    return int(200000 * ease((T - K['leave']) / (K['escape'] - K['leave'] + 1.0))) if T > K['leave'] else 0


def galley_count(T):
    return int(1500 * ease((T - K['chained']) / 1.8)) if T > K['chained'] else 0


def draw_world(c, T, pose):
    z = pose[2]
    inv = 1 / z           # keep icons a constant on-screen size
    # Huguenot regions
    for i, ((lon, lat), rx, ry, name) in enumerate(REGIONS):
        a = ramp(T, K['crescent'] + 0.2 * i, 0.6) * (1 - 0.55 * ramp(T, K['villages'] + 1.5, 2.0))
        a *= 1 - ramp(T, S('havens'), 1.0) * 0.6
        if a <= 0.01:
            continue
        x, y = P(lon, lat)
        rect = skia.Rect.MakeLTRB(x - rx * KX, y - ry * KY, x + rx * KX, y + ry * KY)
        c.drawOval(rect, paint(HUG, int(150 * a)))
        hp = paint((200, 215, 255), int(120 * a), stroke=3)
        hp.setPathEffect(skia.DashPathEffect.Make([16, 10], 0))
        c.drawOval(rect, paint((150, 180, 255), int(230 * a), stroke=5))
        c.save()
        cp = skia.Path()
        cp.addOval(rect)
        c.clipPath(cp, doAntiAlias=True)
        for k in range(-20, 20):
            c.drawLine(x + k * 26, y - 300, x + k * 26 + 300, y + 300, paint((210, 225, 255), int(70 * a), stroke=3))
        c.restore()
    # temples (protected, then demolished)
    if T > K['temples'] - 0.3 and T < S('flight') + 2:
        a = int(255 * ramp(T, K['temples'] - 0.3, 0.5) * (1 - ramp(T, S('flight') + 1, 1.0)))
        for i, (lon, lat) in enumerate(TEMPLES):
            x, y = P(lon, lat)
            ruin = ramp(T, K['demolish'] + 0.15 * i, 0.4)
            temple(c, x, y, 26 * inv, a, ruin)
    # fortified towns (shields)
    if K['towns'] - 0.2 < T < S('where') + 1.5:
        a = int(255 * window(T, K['towns'] - 0.2, S('where') + 1.5))
        for name in ('larochelle', 'montauban', 'nimes'):
            x, y = P(*CITY[name])
            s = 22 * inv
            c.drawPath(smooth([(x - s, y - s), (x + s, y - s), (x + s, y), (x, y + s * 1.3, 's'), (x - s, y)]), paint((240, 236, 220), a))
            c.drawPath(smooth([(x - s, y - s), (x + s, y - s), (x + s, y), (x, y + s * 1.3, 's'), (x - s, y)]), paint((40, 40, 60), a, stroke=3 * inv))
    # dragoons
    if K['dragon'] - 0.3 < T < S('edict') + 1:
        a = int(255 * window(T, K['dragon'] - 0.3, S('edict') + 1))
        for d in DRAGOONS:
            lon, lat = d['p']
            u = ease((T - K['dragon'] - d['d']) / 2.5)
            x0, y0 = P(1.2, 47.4)
            x1, y1 = P(lon, lat)
            pawn_s = 22 * inv
            rider(c, lerp(x0, x1, u), lerp(y0, y1, u), pawn_s, (30, 60, 160), a, ph=T * 9 + d['ph'])
    # houses converting
    if K['billeted'] - 0.3 < T < S('edict') + 1:
        a = int(255 * window(T, K['billeted'] - 0.3, S('edict') + 1))
        for h in HOUSES:
            x, y = P(*h['p'])
            s = 12 * inv
            c.drawRect(skia.Rect.MakeLTRB(x - s, y - s * 0.8, x + s, y), paint((210, 190, 160), a))
            c.drawPath(poly([(x - s * 1.2, y - s * 0.8), (x, y - s * 1.7), (x + s * 1.2, y - s * 0.8)]), paint((150, 70, 50), a))
            tc = K['converts'] + h['conv'] * (K['told'] - K['converts'])
            if T > tc:
                k = ramp(T, tc, 0.3)
                cx, cy = x, y - s * 2.6
                c.drawRect(skia.Rect.MakeLTRB(cx - s * 0.18, cy - s * 0.9, cx + s * 0.18, cy + s * 0.6), paint((250, 230, 150), int(a * k)))
                c.drawRect(skia.Rect.MakeLTRB(cx - s * 0.6, cy - s * 0.5, cx + s * 0.6, cy - s * 0.15), paint((250, 230, 150), int(a * k)))
    # Fontainebleau
    if T < K['huguenots'] + 1 or K['revokes'] - 0.5 < T < S('flight') + 1:
        x, y = P(*CITY['fontainebleau'])
        pulse = 0.5 + 0.5 * math.sin(T * 5)
        c.drawCircle(x, y, (26 + 10 * pulse) * inv, paint(RED, 140, stroke=5 * inv))
    # escape routes + flow of refugees
    if T > K['leave'] - 0.2 and T < S('tolerance') + 1.5:
        fade = 1 - ramp(T, S('tolerance'), 1.5)
        for k, (dest, pts) in enumerate(ROUTES.items()):
            t0 = {'amsterdam': K['dutch'], 'london': K['england'], 'geneva': K['swiss'], 'berlin': K['german']}[dest]
            t0 = min(t0, K['night'] + 0.4 * k)
            res = draw_arrow(c, PL(pts), ramp(T, t0, 2.2), (240, 236, 220), 9 * inv, int(220 * fade), dash=True, t=T)
            if res and T > t0 + 1.5:
                meas, L = res
                for fk, ph in FLOW:
                    if fk != dest:
                        continue
                    u = (T * 0.08 + ph) % 1.0
                    pos, _ = meas.getPosTan(L * u)
                    c.drawCircle(pos.x(), pos.y(), 7 * inv, paint(HUG, int(230 * fade)))
                    c.drawCircle(pos.x(), pos.y(), 7 * inv, paint((255, 255, 255), int(200 * fade), stroke=2 * inv))
    # havens highlight
    for name, pts, t0 in (('Dutch', DUTCH, K['dutch']), ('England', ENGLAND, K['england']), ('Swiss', SWISS, K['swiss']), ('Brand', BRANDENBURG, K['german'])):
        if T > t0 - 0.2 and T < S('galleys'):
            a = ramp(T, t0 - 0.2, 0.6) * (1 - ramp(T, S('galleys') - 0.6, 0.6))
            pth = poly(PL(pts))
            c.drawPath(pth, paint((240, 196, 70), int(80 * a)))
            c.drawPath(pth, paint((240, 196, 70), int(230 * a), stroke=5 * inv))
    # Berlin: 1 in 5
    if T > K['weavers'] + 1.2 and T < S('galleys') + 0.8:
        a = int(255 * window(T, K['weavers'] + 1.2, S('galleys') + 0.8))
        x, y = P(*CITY['berlin'])
        for i in range(25):
            px, py = x - 120 * inv + (i % 5) * 60 * inv, y + 70 * inv + (i // 5) * 62 * inv
            fr = i % 5 == 0
            pawn(c, px, py, 22 * inv, HUG if fr else (150, 140, 130), (240, 240, 240) if fr else None, a)
    # galleys + Camisards
    if T > K['chained'] - 0.3 and T < S('tolerance'):
        a = int(255 * window(T, K['chained'] - 0.3, S('tolerance')))
        x, y = P(*CITY['marseille'])
        x += 60 * inv
        y += 110 * inv
        s = 1 * inv
        c.drawPath(smooth([(x - 120 * s, y), (x + 140 * s, y), (x + 100 * s, y + 30 * s), (x - 100 * s, y + 30 * s)]), paint((80, 50, 30), a))
        for k in range(9):
            ox = x - 100 * s + k * 25 * s
            c.drawLine(ox, y + 10 * s, ox - 30 * s, y + 60 * s + 6 * s * math.sin(T * 3 + k * 0.4), paint((60, 40, 26), a, stroke=4 * s))
        c.drawLine(x, y, x, y - 110 * s, paint((60, 40, 26), a, stroke=5 * s))
        c.drawPath(poly([(x, y - 105 * s), (x + 80 * s, y - 40 * s), (x, y - 30 * s)]), paint((230, 220, 200), a))
    if T > K['camisards'] - 0.3 and T < S('tolerance') + 0.5:
        a = window(T, K['camisards'] - 0.3, S('tolerance') + 0.5)
        x, y = P(3.8, 44.2)
        pulse = 0.6 + 0.4 * math.sin(T * 8)
        glow(c, x, y, 160 * inv, (255, 120, 60), 0.5 * a * pulse)
        for sgn in (-1, 1):
            c.drawLine(x - 40 * inv * sgn, y - 40 * inv, x + 40 * inv * sgn, y + 40 * inv, paint((240, 240, 240), int(255 * a), stroke=8 * inv))
    # city dots
    for name in ('paris', 'fontainebleau', 'larochelle', 'nimes', 'grenoble', 'geneva', 'amsterdam', 'london', 'berlin', 'marseille'):
        x, y = P(*CITY[name])
        c.drawCircle(x, y, 7 * inv, paint((250, 250, 250)))
        c.drawCircle(x, y, 7 * inv, paint((30, 30, 30), stroke=2.5 * inv))


# ======================================================================= labels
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


def LB(t0, t1, where, text, kind=0, dy=-36):
    return (t0, t1, where, text, kind, dy)


LABELS = [
    LB(0.8, K['huguenots'], CITY['fontainebleau'], 'Fontainebleau', 1),
    LB(0.8, K['huguenots'], CITY['paris'], 'Paris'),
    LB(K['nantes'], S('where') + 1, CITY['nantes'], 'Nantes · 1598', 2),
    LB(K['towns'], S('where') + 1.5, CITY['larochelle'], 'La Rochelle'),
    LB(K['towns'] + 0.3, S('where') + 1.5, CITY['montauban'], 'Montauban'),
    LB(K['towns'] + 0.6, S('where') + 1.5, CITY['nimes'], 'Nîmes'),
    LB(K['rochelle'], S('louis'), (-0.7, 46.9), 'Poitou · La Rochelle', 2),
    LB(K['cevennes'], S('louis'), (3.8, 44.8), 'Cévennes · Languedoc', 2),
    LB(K['dauphine'], S('louis'), (5.6, 45.6), 'Dauphiné', 2),
    LB(K['dragon'], S('converts'), (-0.3, 47.2), 'Dragonnades · Poitou 1681', 1),
    LB(K['converts'], S('edict'), (-0.4, 45.3), '"Conversions"', 2),
    LB(K['revokes'] - 0.3, S('flight') + 1, CITY['fontainebleau'], 'Edict of Fontainebleau', 1),
    LB(K['night'], S('havens') + 1, (6.6, 45.1), 'Alpine passes', 0),
    LB(K['night'] + 0.6, S('havens') + 1, (-2.9, 49.6), 'Smugglers\' boats', 0),
    LB(K['dutch'], S('galleys'), CITY['amsterdam'], 'Dutch Republic · ~50,000', 2),
    LB(K['england'], S('galleys'), CITY['london'], 'England · ~50,000', 2),
    LB(K['swiss'], S('galleys'), CITY['geneva'], 'Switzerland · ~20,000', 2),
    LB(K['german'], S('galleys') + 0.8, CITY['berlin'], 'Brandenburg · ~20,000', 2),
    LB(K['potsdam'], S('cost') + 2, CITY['potsdam'], 'Edict of Potsdam · 29 Oct 1685', 1, 60),
    LB(K['weavers'] + 1.4, S('galleys') + 0.8, (13.4, 51.9), 'Berlin, 1700: 1 in 5 French', 1, 150),
    LB(K['chained'], S('tolerance'), (6.0, 42.6), 'Galleys · ~1,500 men', 1),
    LB(K['camisards'], S('tolerance') + 0.5, (3.8, 44.9), 'Camisards · 1702', 1),
]
ACC = {0: None, 1: (210, 50, 40), 2: (240, 190, 60)}


def draw_labels(c, pose, T):
    for t0, t1, (lon, lat), text, kind, dy in LABELS:
        if t0 <= T <= t1:
            a = window(T, t0, t1, 0.35)
            x, y = to_screen(pose, *P(lon, lat))
            label(c, x, y + dy, text, a, accent=ACC[kind], color=(255, 210, 120) if kind == 2 else (255, 255, 255))


# ======================================================================= UI
def panel(c, r, a=1.0, radius=14):
    c.drawRRect(skia.RRect.MakeRectXY(r, radius, radius), paint((14, 16, 18), int(225 * a)))
    c.drawRRect(skia.RRect.MakeRectXY(r, radius, radius), paint((255, 255, 255), int(40 * a), stroke=2))


DATES = [(0.0, 'OCTOBER 18, 1685', 'Fontainebleau'), (K['nantes'] - 0.2, '1598', 'Edict of Nantes'), (S('where'), '1685', 'the Huguenots'),
         (K['dragon'] - 0.3, '1681', 'the dragonnades'), (S('edict'), 'OCTOBER 18, 1685', 'the revocation'), (S('flight'), '1685 – 1700', 'the Refuge'),
         (K['potsdam'] - 0.3, 'OCTOBER 29, 1685', 'Edict of Potsdam'), (K['berlin'] - 0.3, '1700', 'Berlin'), (K['camisards'] - 0.3, '1702', 'the Cévennes'),
         (S('tolerance'), '1787', 'Edict of Tolerance'), (S('refugee'), '1680s', 'England')]


def draw_datebox(c, T):
    a = ramp(T, 0.6, 0.6)
    if a <= 0 or T > TOTAL - 1.0:
        return
    i = max(j for j, d in enumerate(DATES) if T >= d[0])
    t_sw, title, sub = DATES[i]
    k = ramp(T, t_sw, 0.35) if i else 1.0
    c.saveLayerAlpha(None, int(255 * a))
    font = skia.Font(FK, 52)
    w = max(460, font.measureText(title) + 70)
    r = skia.Rect.MakeXYWH(48, 44, w, 124)
    panel(c, r)
    c.drawRect(skia.Rect.MakeXYWH(48, 44, 8, 124), paint(RED))
    c.saveLayerAlpha(None, int(255 * k))
    c.drawTextBlob(skia.TextBlob.MakeFromString(title, font), 78 + 14 * (1 - k), 106, paint((255, 255, 255)))
    c.drawTextBlob(skia.TextBlob.MakeFromString(sub, skia.Font(FB, 30)), 80 + 18 * (1 - k), 150, paint((255, 176, 70)))
    c.restore()
    c.restore()


def draw_counters(c, T):
    a = ramp(T, K['huguenots'], 0.6) * (1 - ramp(T, S('refugee'), 0.5))
    if a <= 0.01:
        return
    c.saveLayerAlpha(None, int(255 * a))
    r = skia.Rect.MakeXYWH(W - 48 - 290, 44, 290, 222)
    panel(c, r)
    rows = [('HUGUENOTS IN FRANCE', '~800,000', (130, 170, 255)),
            ('FLED', f'{fled(T):,}' if T > K['leave'] else '—', (255, 210, 120)),
            ('SENT TO THE GALLEYS', f'{galley_count(T):,}' if T > K['chained'] else '—', (240, 90, 70))]
    for i, (k, v, colr) in enumerate(rows):
        y = r.top() + 50 + i * 66
        c.drawTextBlob(skia.TextBlob.MakeFromString(k, skia.Font(FB, 19)), r.left() + 20, y - 18, paint((200, 200, 200)))
        c.drawTextBlob(skia.TextBlob.MakeFromString(v, skia.Font(FK, 36)), r.left() + 20, y + 20, paint(colr))
    c.restore()


def engraving(c, x, y, w, h, who, a):
    c.saveLayerAlpha(None, int(255 * a))
    c.drawRect(skia.Rect.MakeXYWH(x - 8, y - 8, w + 16, h + 70), paint((240, 232, 214)))
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), lin((x, y), (x, y + h), [(206, 188, 150), (170, 148, 112)]))
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(x, y, w, h))
    for k in range(60):
        c.drawLine(x - 50 + k * 9, y, x - 50 + k * 9 - 60, y + h, paint((120, 96, 66), 60, stroke=1.2))
    ink = (54, 40, 28)
    cx = x + w / 2
    coat = (90, 96, 110) if who == 'elector' else ink
    c.drawPath(smooth([(cx - w * 0.48, y + h + 10, 's'), (cx - w * 0.42, y + h * 0.78), (cx - w * 0.2, y + h * 0.66), (cx + w * 0.2, y + h * 0.66),
                       (cx + w * 0.42, y + h * 0.78), (cx + w * 0.48, y + h + 10, 's')]), paint(coat))
    if who == 'louis':
        c.drawPath(poly([(cx - w * 0.36, y + h * 0.8), (cx + w * 0.3, y + h * 0.98), (cx + w * 0.26, y + h * 1.02), (cx - w * 0.38, y + h * 0.86)]), paint((60, 90, 170)))
    if who == 'henri':
        c.drawOval(skia.Rect.MakeXYWH(cx - w * 0.3, y + h * 0.6, w * 0.6, h * 0.12), paint((240, 236, 226)))      # ruff
        for k in range(10):
            c.drawLine(cx - w * 0.28 + k * w * 0.06, y + h * 0.61, cx - w * 0.28 + k * w * 0.06, y + h * 0.71, paint(ink, 120, stroke=1.2))
    else:
        c.drawPath(smooth([(cx - 14, y + h * 0.66), (cx + 14, y + h * 0.66), (cx + 8, y + h * 0.86), (cx - 8, y + h * 0.86)]), paint((236, 228, 210)))
    c.drawOval(skia.Rect.MakeXYWH(cx - w * 0.17, y + h * 0.26, w * 0.34, h * 0.4), paint((222, 196, 160)))
    c.drawOval(skia.Rect.MakeXYWH(cx - w * 0.17, y + h * 0.26, w * 0.34, h * 0.4), paint(ink, stroke=2))
    for ex in (-1, 1):
        c.drawCircle(cx + ex * w * 0.065, y + h * 0.43, 3, paint(ink))
    c.drawLine(cx, y + h * 0.44, cx + 4, y + h * 0.52, paint(ink, stroke=2))
    c.drawLine(cx - 10, y + h * 0.58, cx + 10, y + h * 0.58, paint(ink, stroke=2))
    if who == 'henri':
        c.drawPath(smooth([(cx - w * 0.17, y + h * 0.48), (cx - w * 0.12, y + h * 0.64), (cx, y + h * 0.7), (cx + w * 0.12, y + h * 0.64), (cx + w * 0.17, y + h * 0.48),
                           (cx + w * 0.1, y + h * 0.56), (cx, y + h * 0.6), (cx - w * 0.1, y + h * 0.56)]), paint((110, 100, 90)))
        c.drawPath(smooth([(cx - w * 0.18, y + h * 0.36), (cx - w * 0.15, y + h * 0.24), (cx, y + h * 0.21), (cx + w * 0.15, y + h * 0.24), (cx + w * 0.18, y + h * 0.36),
                           (cx + w * 0.1, y + h * 0.29), (cx - w * 0.1, y + h * 0.29)]), paint((100, 90, 80)))
    else:
        wig = (60, 44, 30) if who in ('louis', 'elector') else (236, 232, 222)
        c.drawPath(smooth([(cx - w * 0.2, y + h * 0.42), (cx - w * 0.19, y + h * 0.26), (cx, y + h * 0.2), (cx + w * 0.19, y + h * 0.26),
                           (cx + w * 0.2, y + h * 0.42), (cx + w * 0.14, y + h * 0.3), (cx - w * 0.14, y + h * 0.3)]), paint(wig))
        for ex in (-1, 1):
            for k in range(4):
                c.drawOval(skia.Rect.MakeXYWH(cx + ex * w * 0.22 - 16, y + h * (0.32 + k * 0.08), 32, 22), paint(wig))
    c.restore()
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), paint((90, 70, 50), stroke=3))
    c.restore()


CARDS = [
    ('louis', K['sign'] - 0.3, K['huguenots'] - 0.3, 'Louis XIV', 'King of France'),
    ('henri', K['henri'] - 0.3, S('where'), 'Henri IV', 'Edict of Nantes, 1598'),
    ('louis', S('louis'), S('dragoons') + 1.0, 'Louis XIV', '"One king, one law, one faith"'),
    ('elector', K['potsdam'] - 0.4, K['weavers'] + 1.0, 'Frederick William', 'Elector of Brandenburg'),
]


def draw_cards(c, T):
    for who, t0, t1, name, role in CARDS:
        if not (t0 <= T <= t1):
            continue
        a = window(T, t0, t1)
        x = 60 - 60 * (1 - ramp(T, t0, 0.5))
        y = 200
        engraving(c, x, y, 250, 300, who, a)
        c.saveLayerAlpha(None, int(255 * a))
        f1, f2 = skia.Font(FB, 22), skia.Font(FB, 17)
        c.drawTextBlob(skia.TextBlob.MakeFromString(name, f1), x + 125 - f1.measureText(name) / 2, y + 332, paint((30, 24, 18)))
        c.drawTextBlob(skia.TextBlob.MakeFromString(role, f2), x + 125 - f2.measureText(role) / 2, y + 356, paint((120, 90, 60)))
        c.restore()


CLAUSES = [(K['demolish'], 'Temples to be demolished'), (K['pastors'], 'Pastors: 15 days to leave the kingdom'),
           (K['children'], 'Children baptized Catholic'), (K['forbidden'], 'Emigration forbidden'), (K['galleys'], 'Penalty for men: the galleys')]


def parchment(c, x, y, w, h, a):
    c.saveLayerAlpha(None, int(255 * a))
    c.drawRect(skia.Rect.MakeXYWH(x + 10, y + 14, w, h), paint((0, 0, 0), 100, blur=12))
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), lin((x, y), (x, y + h), [(244, 234, 210), (222, 206, 172)]))
    c.drawRect(skia.Rect.MakeXYWH(x + 10, y + 10, w - 20, h - 20), paint((150, 120, 80), 180, stroke=2))


def draw_edict(c, T):
    t0, t1 = K['revokes'] - 0.4, S('flight') + 0.4
    if not (t0 <= T <= t1):
        return
    a = window(T, t0, t1)
    x, y, w, h = W - 48 - 640, 300, 640, 500
    parchment(c, x, y, w, h, a)
    f = skia.Font(FSB, 34)
    title = 'ÉDIT DE FONTAINEBLEAU'
    c.drawTextBlob(skia.TextBlob.MakeFromString(title, f), x + w / 2 - f.measureText(title) / 2, y + 70, paint((60, 40, 30)))
    f2 = skia.Font(FS, 24)
    sub = 'revoking the Edict of Nantes · October 1685'
    c.drawTextBlob(skia.TextBlob.MakeFromString(sub, f2), x + w / 2 - f2.measureText(sub) / 2, y + 108, paint((110, 80, 60)))
    for i, (tc, text) in enumerate(CLAUSES):
        k = ramp(T, tc - 0.15, 0.35)
        if k <= 0:
            continue
        yy = y + 170 + i * 62
        c.saveLayerAlpha(None, int(255 * k))
        c.drawCircle(x + 50, yy - 9, 12, paint((180, 40, 30)))
        c.drawTextBlob(skia.TextBlob.MakeFromString(text, skia.Font(FB, 28)), x + 78 + 20 * (1 - k), yy, paint((40, 30, 24)))
        c.restore()
    # royal seal
    if T > K['revokes']:
        k = ramp(T, K['revokes'], 0.3)
        sx, sy = x + w - 90, y + h - 80
        c.drawCircle(sx, sy, 46 * (1.6 - 0.6 * k), paint((150, 30, 30), int(230 * k)))
        c.drawCircle(sx, sy, 32 * (1.6 - 0.6 * k), paint((200, 70, 60), int(200 * k), stroke=3))
    c.restore()


def draw_refugee(c, T):
    t0 = K['word'] - 0.3
    if T < t0 or T > TOTAL - 0.9:
        return
    a = min(ramp(T, t0, 0.5), 1 - ramp(T, TOTAL - 1.3, 0.4))
    x, y, w, h = W / 2 - 430, 300, 860, 400
    parchment(c, x, y, w, h, a)
    f = skia.Font(FS, 40)
    t1 = 'réfugié'
    c.drawTextBlob(skia.TextBlob.MakeFromString(t1, f), x + 70, y + 110, paint((110, 80, 60)))
    c.drawTextBlob(skia.TextBlob.MakeFromString('(French: "one who has taken refuge")', skia.Font(FS, 26)), x + 250, y + 108, paint((140, 110, 80)))
    k = ramp(T, K['refugee'] - 0.1, 0.6)
    fr = skia.Font(FK, 110)
    word = 'REFUGEE'
    ww = fr.measureText(word)
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(x + w / 2 - ww / 2 - 10, y + 140, (ww + 20) * k, 160))
    c.drawTextBlob(skia.TextBlob.MakeFromString(word, fr), x + w / 2 - ww / 2, y + 270, paint((40, 30, 24)))
    c.restore()
    f3 = skia.Font(FB, 24)
    note = 'English, 1680s: first used for the Huguenots'
    c.drawTextBlob(skia.TextBlob.MakeFromString(note, f3), x + w / 2 - f3.measureText(note) / 2, y + 340, paint((110, 80, 60)))
    c.restore()


def draw_tolerance(c, T):
    t0, t1 = K['y1787'] - 0.3, E('tolerance')
    if not (t0 <= T <= t1):
        return
    a = window(T, t0, t1)
    c.saveLayerAlpha(None, int(255 * a))
    r = skia.Rect.MakeXYWH(W / 2 - 330, 380, 660, 190)
    panel(c, r)
    f = skia.Font(FK, 64)
    t = '1685  →  1787'
    c.drawTextBlob(skia.TextBlob.MakeFromString(t, f), W / 2 - f.measureText(t) / 2, 470, paint((255, 255, 255)))
    f2 = skia.Font(FB, 32)
    t2 = '102 years without civil rights'
    c.drawTextBlob(skia.TextBlob.MakeFromString(t2, f2), W / 2 - f2.measureText(t2) / 2, 530, paint((255, 176, 70)))
    c.restore()


# ---------------------------------------------------------------- subtitles
def chunks():
    out = []
    for sid, seg in SEG.items():
        cur = []
        for w in TIM[sid]['words']:
            cur.append(w)
            if len(cur) >= 7 or w['w'][-1] in '.,:;?!':
                out.append((seg['start'] + LEAD + cur[0]['s'], seg['start'] + LEAD + cur[-1]['e'] + 0.15, cur))
                cur = []
        if cur:
            out.append((seg['start'] + LEAD + cur[0]['s'], seg['start'] + LEAD + cur[-1]['e'] + 0.15, cur))
    return out


CHUNKS = chunks()


def draw_subs(c, T):
    for i, (t0, t1, ws) in enumerate(CHUNKS):
        nxt = CHUNKS[i + 1][0] if i + 1 < len(CHUNKS) else t1
        if t0 - 0.05 <= T < max(t1, min(nxt, t1 + 0.6)):
            text = ' '.join(w['w'] for w in ws)
            for a_, b_ in CFG.get('phrases', []):
                text = text.replace(a_, b_)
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


def frame(f):
    T = f / FPS
    pose = cam_at(min(T, TOTAL - 0.01))
    s = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    c = s.getCanvas()
    c.clear(col(30, 60, 96))
    cx, cy, z = pose
    c.save()
    c.translate(W / 2, H / 2)
    c.scale(z, z)
    c.translate(-cx, -cy)
    c.save()
    c.scale(1 / R_IMG, 1 / R_IMG)
    c.drawImage(mapimg(), 0, 0, SAMP)
    c.restore()
    draw_world(c, T, pose)
    c.restore()
    draw_labels(c, pose, T)
    img = s.toarray()[..., :3].astype(np.float32) / 255
    img = img * VIGN
    img = np.clip((img - 0.5) * 1.06 + 0.5, 0, 1) * np.array([1.03, 1.0, 0.96], np.float32)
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
        draw_counters(c2, T)
        draw_cards(c2, T)
        draw_edict(c2, T)
        draw_tolerance(c2, T)
        draw_refugee(c2, T)
        draw_subs(c2, T)
    return s2.toarray()[..., :3]


# ======================================================================= audio
SR = 48000


def make_audio(path):
    from scipy.signal import butter, sosfilt, resample_poly
    import soundfile as sf
    rng = np.random.default_rng(1685)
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
    intensity = np.interp(ts, [0, S('louis'), S('dragoons'), S('edict'), S('flight'), S('havens'), S('cost'), S('galleys'), S('tolerance'), S('refugee'), TOTAL],
                          [0.45, 0.5, 0.75, 0.95, 0.9, 0.7, 0.55, 0.8, 0.5, 0.45, 0.0])
    # sombre psalm-like organ chords (Protestant hymn colour), D minor
    prog = [[50, 57, 62, 65], [46, 53, 58, 62], [48, 55, 60, 64], [45, 52, 57, 61]]
    dur = 4.0
    t0 = 0.0
    k = 0
    while t0 < TOTAL:
        L = int(dur * SR)
        tt = np.arange(L) / SR
        env = np.minimum(1, tt / 0.8) * np.minimum(1, (dur - tt) / 0.8)
        chord = np.zeros(L)
        for m in prog[k % 4]:
            f = 440 * 2 ** ((m - 69) / 12)
            for h, a in ((1, 1.0), (2, 0.5), (3, 0.25), (4, 0.15)):
                chord += a * np.sin(2 * np.pi * f * h * tt)
        add(music, chord * env * 0.022, t0)
        t0 += dur
        k += 1
    music = F(music.T, 'lowpass', 2200).T
    music *= (0.6 + 0.6 * intensity)[:, None]
    # low drum pulse in the persecution part
    beat = 60 / 84
    tb = 0.0
    while tb < TOTAL - 1:
        it = float(np.interp(tb, ts[::480], intensity[::480]))
        if it > 0.7:
            L = int(0.4 * SR)
            tt = np.arange(L) / SR
            add(music, np.sin(2 * np.pi * (52 * tt - 18 * tt * tt)) * np.exp(-tt / 0.2), tb, 0.3 * it)
        tb += beat

    def boom(dur=3.0, f=44):
        L = int(dur * SR)
        tt = np.arange(L) / SR
        return np.sin(2 * np.pi * (f * tt - 5 * tt * tt)) * np.exp(-tt / 0.8) + F(rng.normal(0, 1, L), 'lowpass', 250) * np.exp(-tt / 0.35) * 0.7

    def bed(dur, lo, hi, g, fade=0.8):
        L = int(dur * SR)
        tt = np.arange(L) / SR
        return F(rng.normal(0, 1, L), 'bandpass', [lo, hi]) * np.minimum(1, tt / fade) * np.minimum(1, (dur - tt) / fade) * g

    for t0, g in ((K['sign'], 0.5), (K['crime'], 0.45), (K['dragon'], 0.45), (K['revokes'], 0.6), (S('flight'), 0.4), (K['chained'], 0.45),
                  (K['refugee'], 0.55)):
        add(sfx, boom(), t0, g)
    # quill + seal
    add(sfx, bed(1.4, 3000, 9000, 0.05, 0.1), K['sign'] - 0.2, 1, 0.6)
    L = int(0.4 * SR)
    tt = np.arange(L) / SR
    add(sfx, F(rng.normal(0, 1, L), 'lowpass', 600) * np.exp(-tt / 0.05), K['revokes'], 0.5)
    # hoofbeats for the dragoons
    for j in range(int((S('converts') - K['dragon']) / 0.18)):
        tt = np.arange(int(0.08 * SR)) / SR
        add(sfx, F(rng.normal(0, 1, len(tt)), 'bandpass', [120, 900]) * np.exp(-tt / 0.02), K['dragon'] + j * 0.18 + rng.uniform(0, 0.04), 0.12, 0.4 + 0.2 * (j % 2))
    # crash of demolished temples
    for i in range(len(TEMPLES)):
        L = int(0.8 * SR)
        tt = np.arange(L) / SR
        add(sfx, F(rng.normal(0, 1, L), 'lowpass', 1200) * np.exp(-tt / 0.15), K['demolish'] + 0.15 * i, 0.05, rng.uniform(0.3, 0.7))
    # night wind + waves during the flight, chains for the galleys
    add(sfx, bed(S('havens') - S('flight') + 2, 150, 700, 0.09), S('flight'))
    for j in range(5):
        L = int(0.3 * SR)
        tt = np.arange(L) / SR
        add(sfx, (np.sin(2 * np.pi * rng.uniform(1800, 3000) * tt) + 0.6 * np.sin(2 * np.pi * rng.uniform(4000, 6000) * tt)) * np.exp(-tt / 0.06),
            K['chained'] + j * 0.22, 0.07)
    # bell for the edict of tolerance
    L = int(3 * SR)
    tt = np.arange(L) / SR
    add(sfx, sum(np.sin(2 * np.pi * f * tt) * a for f, a in ((330, 1), (660.5, 0.5), (825, 0.3))) * np.exp(-tt / 1.2), K['y1787'], 0.08)

    env = F(np.abs(voice), 'lowpass', 6, 1)
    d = np.clip(env / (env.max() * 0.18 + 1e-9), 0, 1)
    music *= (1 - 0.45 * d)[:, None]
    sfx *= (1 - 0.3 * d)[:, None]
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
