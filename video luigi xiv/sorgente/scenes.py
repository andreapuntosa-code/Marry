"""The 11 scenes. Each one is a list of depth layers (static image + optional animated drawing)."""
import math

import cv2
import numpy as np
import skia

from kit import *  # noqa: F401,F403
from kit import W, H, M, LW, LH

GOLD = (255, 196, 96)


class Layer:
    def __init__(self, d, img=None, dyn=None):
        self.d, self.img, self.dyn = d, img, dyn


class Scene:
    def __init__(self):
        self.layers = []
        self.screen = None      # screen-space animated overlay (particles near the lens)
        self.grade = dict(sat=1.0, warm=0.0, contrast=1.0, lift=(0, 0, 0), gain=(1, 1, 1))

    def static(self, d, draw, blur=0.0, dyn=None):
        s = skia.Surface.MakeRaster(skia.ImageInfo.Make(LW, LH, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
        c = s.getCanvas()
        c.clear(0)
        c.translate(M, M)
        draw(c)
        img = s.makeImageSnapshot()
        if blur > 0:
            a = img.toarray()
            a = cv2.GaussianBlur(a, (0, 0), blur)
            img = skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)
        self.layers.append(Layer(d, img, dyn))

    def anim(self, d, dyn):
        self.layers.append(Layer(d, None, dyn))


def sky(c, stops, pos=None):
    c.drawRect(skia.Rect.MakeLTRB(-M, -M, W + M, H + M), lin((0, -M), (0, H + M), stops, pos))


def img_layer(arr):
    return skia.Image.fromarray(np.ascontiguousarray(arr), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)


def cloud_layer(sc, d, seed, color, alpha, y0, y1, lit=None, thresh=(0.45, 0.75), speed=6.0):
    arr = clouds_image(LW + 600, y1 - y0, seed, color, alpha, thresh, lit)
    img = img_layer(arr)
    fade_h = y1 - y0

    def dyn(c, t, img=img):
        c.drawImage(img, -M - 300 + (t * speed) % 300, y0)
    sc.anim(d, dyn)


# ============================================================ 1. king: the Sun King on his balcony

def scene_king():
    sc = Scene()
    sc.grade = dict(sat=1.1, warm=0.12, contrast=1.08)
    SUN = (540, 860)

    def back(c):
        sky(c, [(26, 22, 48), (120, 60, 70), (238, 130, 70), (255, 200, 120)], [0, 0.35, 0.62, 0.8])
        glow(c, *SUN, 900, (255, 170, 80), 0.55)
        glow(c, *SUN, 340, (255, 220, 150), 0.8)
        c.drawCircle(*SUN, 150, paint((255, 240, 205)))
    sc.static(0.0, back)
    cloud_layer(sc, 0.05, 11, (120, 70, 80), 0.6, 250, 750, lit=(255, 190, 120), speed=8)
    sc.anim(0.1, lambda c, t: god_rays(c, SUN[0], SUN[1], 22, 1300, (255, 200, 120), 0.10, t))

    def pal(c):
        base = 1520
        palace(c, -300, 1380, base, 520, (52, 32, 34), (40, 24, 26), (255, 186, 90), lit_amt=0.9, n_bays=34)
        # central terrace + balcony where the king stands
        c.drawRect(skia.Rect.MakeLTRB(340, 960, 740, 1000), paint((46, 28, 30)))
        for i in range(40):
            c.drawRect(skia.Rect.MakeLTRB(344 + i * 10, 925, 349 + i * 10, 962), paint((46, 28, 30)))
        c.drawRect(skia.Rect.MakeLTRB(336, 918, 744, 928), paint((46, 28, 30)))
        draw_figure(c, 'king', 545, 962, 210, (24, 14, 16), facing=1, rimlight=(0, -1, (255, 210, 140), 210, 3))
        # gravel courtyard
        c.drawRect(skia.Rect.MakeLTRB(-M, base, W + M, H + M), lin((0, base), (0, H + M), [(90, 56, 40), (30, 18, 16)]))
    sc.static(0.45, pal)

    def gate(c):
        y0 = 1640
        gp = lin((0, y0 - 200), (0, H + M), [(255, 214, 120), (160, 100, 30)])
        for i in range(-8, 26):
            x = i * 58
            c.drawRect(skia.Rect.MakeLTRB(x - 6, y0, x + 6, H + M), gp)
            c.drawPath(poly([(x - 14, y0 + 4), (x, y0 - 50), (x + 14, y0 + 4)]), gp)
        c.drawRect(skia.Rect.MakeLTRB(-M, y0 + 70, W + M, y0 + 88), gp)
        c.drawRect(skia.Rect.MakeLTRB(-M, y0 + 330, W + M, y0 + 348), gp)
        # sun emblem
        c.drawCircle(540, y0 + 210, 95, gp)
        for k in range(16):
            a = k * math.pi / 8
            c.drawPath(poly([(540 + math.cos(a - 0.12) * 90, y0 + 210 + math.sin(a - 0.12) * 90), (540 + math.cos(a) * 170, y0 + 210 + math.sin(a) * 170),
                             (540 + math.cos(a + 0.12) * 90, y0 + 210 + math.sin(a + 0.12) * 90)]), gp)
        c.drawCircle(540, y0 + 210, 60, paint((120, 70, 20)))
    sc.static(1.0, gate, blur=5)

    def dust(c, t):
        rng = np.random.default_rng(1)
        for i in range(70):
            x = (rng.uniform(0, W) + t * rng.uniform(-8, 8)) % W
            y = (rng.uniform(0, H) - t * rng.uniform(5, 20)) % H
            c.drawCircle(x, y, rng.uniform(1, 3), paint((255, 220, 160), int(rng.uniform(40, 140)), blend=skia.BlendMode.kPlus))
    sc.screen = dust
    return sc


# ============================================================ 2. village at dawn, peasant

def village_layers(sc, mood='dawn', snow=False, ruined=False):
    """Shared village composition (used by village, famine, winter)."""
    P = {
        'dawn': dict(hills=[(150, 150, 175), (118, 118, 140)], trees=(70, 70, 80), wall=(150, 125, 100), roof=(120, 96, 60), ground=(96, 72, 52), furrow=(70, 50, 36), win=None),
        'famine': dict(hills=[(130, 124, 112), (110, 104, 94)], trees=(60, 56, 52), wall=(120, 108, 92), roof=(90, 80, 62), ground=(104, 92, 74), furrow=(82, 72, 58), win=None),
        'winter': dict(hills=[(170, 182, 205), (140, 152, 178)], trees=(40, 46, 62), wall=(90, 84, 92), roof=(70, 64, 70), ground=(120, 134, 166), furrow=(104, 118, 150), win=(255, 170, 80)),
    }[mood]

    def hills(c):
        hill(c, -M, W + M, 1120, 220, 4, P['hills'][0])
        hill(c, -M, W + M, 1200, 160, 9, P['hills'][1])
    sc.static(0.15, hills, blur=1.5)

    def trees(c):
        rng = np.random.default_rng(2)
        for i in range(16):
            x = rng.uniform(-300, W + 300)
            if snow or ruined:
                dead_tree(c, x, 1235, rng.uniform(150, 240), P['trees'], seed=i, width=0.7)
            elif i % 3:
                poplar(c, x, 1235, rng.uniform(160, 260), P['trees'])
            else:
                oak(c, x, 1240, rng.uniform(120, 180), P['trees'], seed=i)
        c.drawRect(skia.Rect.MakeLTRB(-M, 1230, W + M, H + M), paint(P['ground']))
    sc.static(0.3, trees, blur=0.8)

    chimneys = []

    def houses(c):
        for x, w, h in ((140, 230, 190), (420, 280, 220), (760, 240, 200), (1020, 200, 170)):
            win = P['win'] if (mood == 'winter' and x == 420) else None
            chimneys.append(cottage(c, x, 1290, w, h, P['wall'], P['roof'], window=win, snow=snow, door=True))
        c.drawRect(skia.Rect.MakeLTRB(-M, 1286, W + M, H + M), paint(P['ground']))
    sc.static(0.45, houses)

    def field(c):
        c.drawRect(skia.Rect.MakeLTRB(-M, 1300, W + M, H + M), lin((0, 1300), (0, H + M), [P['ground'], mix(P['ground'], (0, 0, 0), 0.35)]))
        furrows(c, -M, W + M, 1310, H + M, (540, 1180), P['furrow'], n=34, width=3)
    sc.static(0.7, field)
    return chimneys


def smoke(c, x, y, t, color=(200, 196, 200), alpha=60, rise=60, seed=0):
    for k in range(14):
        age = ((t * 0.4 + k / 14 + seed * 0.13) % 1.0)
        yy = y - age * rise * 8
        xx = x + age * 120 + 18 * math.sin(age * 6 + seed + t)
        r = 14 + age * 70
        c.drawCircle(xx, yy, r, paint(color, int(alpha * (1 - age) * min(1, age * 6)), blur=r * 0.5))


def scene_village():
    sc = Scene()
    sc.grade = dict(sat=1.05, warm=0.05, contrast=1.05)

    def back(c):
        sky(c, [(90, 120, 170), (190, 170, 190), (255, 190, 160), (255, 214, 170)], [0, 0.4, 0.58, 0.66])
        glow(c, 240, 1130, 700, (255, 190, 130), 0.5)
        c.drawCircle(240, 1130, 70, paint((255, 236, 200)))
    sc.static(0.0, back)
    cloud_layer(sc, 0.05, 21, (210, 160, 170), 0.55, 0, 900, lit=(255, 225, 200), speed=5)
    chim = village_layers(sc, 'dawn')
    sc.anim(0.46, lambda c, t: [smoke(c, x, y, t, seed=i) for i, (x, y) in enumerate(chim)])

    def mist(c, t):
        for i in range(5):
            y = 1200 + i * 40
            c.drawRect(skia.Rect.MakeLTRB(-M, y - 30, W + M, y + 30), paint((255, 226, 210), 40, blur=30))
    sc.anim(0.5, mist)

    def peasant(c, t):
        draw_figure(c, 'peasant', 760 - t * 22, 1930, 560, (30, 22, 20), walk=t * 3.2, facing=-1, rimlight=(-1, -0.6, (255, 200, 150), 220, 4))
    sc.anim(0.9, peasant)
    return sc


# ============================================================ 3. taxes: table with coins, collector in the doorway

def interior_back(c, door=True, collector=True, window=False, light=(255, 226, 180)):
    c.drawRect(skia.Rect.MakeLTRB(-M, -M, W + M, H + M), lin((0, 0), (0, H), [(46, 32, 24), (30, 20, 16)]))
    for i in range(-4, 14):
        c.drawRect(skia.Rect.MakeLTRB(i * 120, -M, i * 120 + 10, 1300), paint((24, 16, 12)))
    c.drawRect(skia.Rect.MakeLTRB(-M, 260, W + M, 300), paint((36, 24, 18)))
    if door:
        c.drawRect(skia.Rect.MakeLTRB(300, 520, 640, 1300), paint(light))
        glow(c, 470, 900, 600, light, 0.25)
        if collector:
            draw_figure(c, 'default', 470, 1300, 640, (20, 14, 12))
            c.drawPath(poly([(400, 726), (470, 690), (540, 726), (500, 712), (470, 705), (440, 712)]), paint((20, 14, 12)))
    if window:
        c.drawRect(skia.Rect.MakeLTRB(620, 420, 900, 760), paint(light))
        c.drawLine(760, 420, 760, 760, paint((30, 20, 16), stroke=10))
        c.drawLine(620, 590, 900, 590, paint((30, 20, 16), stroke=10))
        glow(c, 760, 590, 500, light, 0.2)


def table(c, y0=1280, color=(98, 62, 36)):
    c.drawPath(poly([(-M, y0), (W + M, y0), (W + M, H + M), (-M, H + M)]), lin((0, y0), (0, H + M), [color, mix(color, (0, 0, 0), 0.55)]))
    rng = np.random.default_rng(4)
    for i in range(30):
        y = y0 + 20 + i * 34 + rng.uniform(-6, 6)
        c.drawLine(-M, y, W + M, y + rng.uniform(-8, 8), paint(mix(color, (0, 0, 0), 0.3), 120, stroke=2))
    c.drawRect(skia.Rect.MakeLTRB(-M, y0 - 6, W + M, y0 + 6), paint(mix(color, (255, 255, 255), 0.15)))


def coin_stack(c, x, y, n, r=46):
    for k in range(n):
        yy = y - k * 9
        c.drawOval(skia.Rect.MakeLTRB(x - r, yy - r * 0.36, x + r, yy + r * 0.36), paint((150, 104, 30)))
        c.drawOval(skia.Rect.MakeLTRB(x - r, yy - r * 0.36 - 5, x + r, yy + r * 0.36 - 5), paint((236, 186, 80)))
    c.drawOval(skia.Rect.MakeLTRB(x - r * 0.7, y - (n - 1) * 9 - r * 0.25 - 5, x + r * 0.7, y - (n - 1) * 9 + r * 0.25 - 5), paint((255, 222, 130), stroke=2))


def scene_taxes():
    sc = Scene()
    sc.grade = dict(sat=1.05, warm=0.15, contrast=1.12)
    sc.static(0.2, lambda c: interior_back(c), blur=5)

    def tab(c):
        table(c)
        # ledger
        c.drawPath(poly([(120, 1500), (480, 1470), (520, 1700), (130, 1740)]), paint((222, 208, 176)))
        c.drawLine(320, 1485, 325, 1720, paint((150, 130, 100), stroke=3))
        for i in range(8):
            c.drawLine(150, 1530 + i * 24, 300, 1525 + i * 24, paint((80, 70, 60), 160, stroke=2))
            c.drawLine(345, 1520 + i * 24, 480, 1515 + i * 24, paint((80, 70, 60), 160, stroke=2))
        # coins
        for x, y, n in ((640, 1620, 9), (740, 1580, 6), (700, 1700, 12), (820, 1690, 4)):
            coin_stack(c, x, y, n)
        for x, y in ((560, 1760), (880, 1780), (600, 1810)):
            c.drawOval(skia.Rect.MakeLTRB(x - 40, y - 14, x + 40, y + 14), paint((236, 186, 80)))
        # salt bowl
        c.drawOval(skia.Rect.MakeLTRB(820, 1420, 1040, 1490), paint((60, 40, 26)))
        c.drawPath(smooth([(830, 1455), (930, 1400), (1030, 1455), (930, 1470)]), paint((240, 240, 236)))
        # inkwell + quill
        c.drawRect(skia.Rect.MakeLTRB(160, 1380, 230, 1460), paint((20, 20, 26)))
        c.drawPath(smooth([(200, 1390), (250, 1200), (300, 1060), (270, 1220)]), paint((236, 230, 220)))
    sc.static(0.7, tab)
    sc.anim(0.71, lambda c, t: glow(c, 700, 1650, 360, (255, 190, 90), 0.25 + 0.04 * math.sin(t * 11)))

    def candle(c):
        c.drawRect(skia.Rect.MakeLTRB(890, 1300, 990, 1900), lin((0, 1300), (0, 1900), [(236, 220, 190), (160, 140, 110)]))
    sc.static(0.95, candle, blur=7)

    def cflame(c, t):
        glow(c, 940, 1270, 520, (255, 170, 70), 0.35)
        flame(c, 940, 1300, 40, t)
    sc.anim(0.95, cflame)
    return sc


# ============================================================ 4. Versailles gardens

def scene_versailles():
    sc = Scene()
    sc.grade = dict(sat=1.12, warm=0.06, contrast=1.06)
    sc.static(0.0, lambda c: sky(c, [(70, 120, 200), (130, 170, 225), (220, 225, 230)], [0, 0.4, 0.62]))
    cloud_layer(sc, 0.05, 31, (250, 250, 252), 0.9, 80, 900, lit=(255, 255, 255), thresh=(0.5, 0.8), speed=10)

    def pal(c):
        c.drawRect(skia.Rect.MakeLTRB(-M, 1060, W + M, 1140), paint((90, 120, 90)))
        palace(c, -M, W + M, 1150, 340, (226, 210, 182), (120, 110, 110), (150, 165, 185), lit_amt=1.0, n_bays=40)
        # gilded roof trophies
        for i in range(0, 40, 2):
            x = -M + (W + 2 * M) / 40 * i
            c.drawCircle(x, 790, 6, paint(GOLD))
    sc.static(0.4, pal, blur=0.6)

    def parterre(c):
        c.drawRect(skia.Rect.MakeLTRB(-M, 1150, W + M, H + M), lin((0, 1150), (0, 1700), [(214, 198, 170), (190, 172, 140)]))
        hedge = paint((52, 92, 50))
        for row in range(4):
            y = 1190 + row * row * 30 + row * 40
            h = 22 + row * 16
            for i in range(-6, 16):
                x = i * 130 + (row % 2) * 65
                c.drawPath(smooth([(x, y), (x + 50, y - h * 0.4), (x + 100, y), (x + 50, y + h * 0.5)]), hedge)
        c.drawRect(skia.Rect.MakeLTRB(-M, 1420, W + M, 1470), paint((52, 92, 50)))
        # fountain basin
        c.drawOval(skia.Rect.MakeLTRB(150, 1500, 930, 1700), paint((200, 190, 170)))
        c.drawOval(skia.Rect.MakeLTRB(175, 1515, 905, 1685), lin((0, 1515), (0, 1685), [(120, 160, 200), (70, 110, 150)]))
        # gilded statue group in the middle
        c.drawRect(skia.Rect.MakeLTRB(500, 1520, 580, 1610), paint((200, 150, 60)))
        draw_figure(c, 'woman', 540, 1530, 150, (230, 176, 70))
    sc.static(0.65, parterre)

    def water(c, t):
        rng = np.random.default_rng(5)
        for j in range(5):
            jx = 260 + j * 140
            hgt = 260 if j == 2 else 150
            for k in range(26):
                u = ((t * 1.3 + k / 26 + j * 0.17) % 1.0)
                spread = rng.uniform(-1, 1) * 40
                x = jx + spread * u
                y = 1600 - hgt * 4 * u * (1 - u) * 1.0
                c.drawCircle(x, y, 4 + 3 * u, paint((235, 245, 255), int(200 * (1 - u * 0.6))))
            c.drawCircle(jx, 1600 - hgt * 0.95, 30, paint((255, 255, 255), 60, blur=16))
    sc.anim(0.66, water)

    def courtiers(c, t):
        for i, (x0, sp, kind) in enumerate(((-100, 35, 'woman'), (40, 35, 'default'), (900, -30, 'woman'), (1000, -30, 'king'))):
            x = x0 + t * sp
            draw_figure(c, kind, x, 1460, 120, (60, 40, 50), walk=t * 4 + i, facing=1 if sp > 0 else -1)
    sc.anim(0.6, courtiers)

    def topiary(c):
        for x in (-200, 160, 900, 1260):
            c.drawPath(poly([(x - 110, 2150), (x, 1450), (x + 110, 2150)]), paint((38, 72, 40)))
            c.drawRect(skia.Rect.MakeLTRB(x - 120, 2150, x + 120, 2300), paint((150, 120, 90)))
    sc.static(1.0, topiary, blur=7)
    return sc


# ============================================================ 5. black bread and soup

def scene_bread():
    sc = Scene()
    sc.grade = dict(sat=0.85, warm=0.08, contrast=1.15)
    sc.static(0.2, lambda c: interior_back(c, door=False, window=True, light=(180, 190, 200)), blur=6)

    def tab(c):
        table(c, 1150, (84, 56, 36))
        # black bread
        c.drawPath(smooth([(180, 1380), (300, 1180), (560, 1150), (700, 1260), (680, 1430), (420, 1470)]), lin((0, 1150), (0, 1470), [(92, 60, 38), (40, 26, 18)]))
        for k in range(4):
            c.drawPath(smooth([(300 + k * 90, 1220), (330 + k * 90, 1300), (320 + k * 90, 1380)], closed=False), paint((30, 18, 12), stroke=6))
        c.drawPath(smooth([(260, 1240), (420, 1170), (580, 1180)], closed=False), paint((150, 110, 70), 150, stroke=5))
        # crumbs + knife
        for x, y in ((720, 1480), (690, 1520), (760, 1460)):
            c.drawCircle(x, y, 7, paint((80, 52, 34)))
        c.drawPath(poly([(120, 1600), (520, 1560), (522, 1574), (124, 1614)]), paint((170, 170, 170)))
        c.drawPath(poly([(520, 1556), (660, 1545), (664, 1585), (524, 1580)]), paint((60, 38, 24)))
        # wooden bowl of soup
        c.drawPath(smooth([(560, 1600, 's'), (620, 1760), (800, 1800), (980, 1760), (1040, 1600, 's')]), lin((0, 1600), (0, 1800), [(110, 70, 40), (50, 30, 20)]))
        c.drawOval(skia.Rect.MakeLTRB(560, 1560, 1040, 1640), paint((120, 80, 46)))
        c.drawOval(skia.Rect.MakeLTRB(580, 1570, 1020, 1630), paint((96, 92, 60)))
    sc.static(0.6, tab)

    def steam(c, t):
        for k in range(8):
            age = (t * 0.35 + k / 8) % 1
            x = 800 + 60 * math.sin(age * 7 + k) + (k - 4) * 18
            y = 1590 - age * 520
            c.drawCircle(x, y, 20 + age * 50, paint((220, 220, 220), int(50 * (1 - age) * min(1, age * 5)), blur=24))
    sc.anim(0.6, steam)

    def candle(c):
        c.drawRect(skia.Rect.MakeLTRB(820, 860, 880, 1150), paint((210, 196, 170)))
    sc.static(0.35, candle, blur=4)
    sc.anim(0.35, lambda c, t: (glow(c, 850, 840, 300, (255, 170, 70), 0.3), flame(c, 850, 860, 26, t)))
    return sc


# ============================================================ 6. war: soldiers marching through the village

def scene_war():
    sc = Scene()
    sc.grade = dict(sat=0.75, warm=-0.02, contrast=1.12)
    sc.static(0.0, lambda c: sky(c, [(110, 112, 112), (160, 158, 150), (190, 186, 176)], [0, 0.5, 0.65]))
    cloud_layer(sc, 0.05, 41, (90, 90, 92), 0.85, 0, 1000, speed=14)

    def back(c):
        hill(c, -M, W + M, 1160, 140, 7, (120, 120, 116))
        for x, w, h in ((-60, 220, 170), (240, 260, 200), (640, 230, 180), (960, 260, 190)):
            cottage(c, x, 1260, w, h, (126, 116, 104), (96, 88, 72))
        c.drawRect(skia.Rect.MakeLTRB(-M, 1256, W + M, H + M), paint((100, 94, 80)))
    sc.static(0.25, back, blur=2)

    def road(c):
        c.drawRect(skia.Rect.MakeLTRB(-M, 1300, W + M, H + M), lin((0, 1300), (0, 1600), [(120, 108, 90), (80, 70, 58)]))
    sc.static(0.5, road)

    def troops(c, t):
        for i in range(11):
            x = -260 + i * 120 + t * 70
            kind = 'soldier'
            p = draw_figure(c, kind, x, 1470, 300, (40, 36, 40), walk=t * 5 + i * 0.4, facing=1)
            # red-white facings: a hint of colour
            c.drawRect(skia.Rect.MakeLTRB(x - 6, 1470 - 300 * 0.78, x + 6, 1470 - 300 * 0.45), paint((200, 190, 170), 120))
        # flag bearer
        fx = -260 + 5.5 * 120 + t * 70
        c.drawLine(fx, 1470 - 280, fx, 1470 - 620, paint((40, 32, 28), stroke=6))
        path = skia.Path()
        path.moveTo(fx, 1470 - 610)
        for k in range(13):
            u = k / 12
            path.lineTo(fx + u * 230, 1470 - 610 + 14 * math.sin(t * 6 - u * 5) * u)
        for k in range(12, -1, -1):
            u = k / 12
            path.lineTo(fx + u * 230, 1470 - 460 + 14 * math.sin(t * 6 - u * 5) * u)
        path.close()
        c.drawPath(path, paint((236, 232, 222)))
        c.drawCircle(fx + 115, 1470 - 535 + 10 * math.sin(t * 6 - 2.5) * 0.5, 22, paint((200, 170, 70)))
        # dust from the march
        for k in range(14):
            age = (t * 0.6 + k / 14) % 1
            c.drawCircle(-200 + k * 110 + t * 70 - age * 60, 1470 - age * 120, 30 + age * 60, paint((150, 140, 120), int(50 * (1 - age)), blur=30))
    sc.anim(0.55, troops)

    def mother(c):
        draw_figure(c, 'woman', 200, 2100, 860, (22, 20, 20), facing=1, rimlight=(1, -0.4, (200, 200, 200), 120, 4))
    sc.static(0.9, mother, blur=2.5)

    def grass(c):
        grass_tufts(c, -M, W + M, 2050, 220, (30, 32, 26), 8, n=90)
    sc.static(1.0, grass, blur=6)
    return sc


# ============================================================ 7. exile by night

def stars(c, n, seed, y1=1100):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        c.drawCircle(rng.uniform(-M, W + M), rng.uniform(-M, y1), rng.uniform(0.6, 2.0), paint((230, 236, 255), int(rng.uniform(60, 220))))


def scene_exile():
    sc = Scene()
    sc.grade = dict(sat=0.9, warm=-0.12, contrast=1.1)

    def back(c):
        sky(c, [(6, 10, 26), (16, 26, 56), (40, 56, 96)], [0, 0.45, 0.62])
        stars(c, 260, 7)
        glow(c, 760, 520, 420, (180, 200, 255), 0.25)
        c.drawCircle(760, 520, 62, paint((236, 240, 255)))
    sc.static(0.0, back)

    def hills(c):
        hill(c, -M, W + M, 1150, 200, 12, (24, 32, 56))
        church(c, 240, 1030, 230, (14, 18, 34), lit=(255, 190, 110))
        hill(c, -M, W + M, 1240, 120, 13, (16, 22, 40))
    sc.static(0.25, hills, blur=0.8)

    def road(c):
        c.drawRect(skia.Rect.MakeLTRB(-M, 1230, W + M, H + M), paint((12, 16, 30)))
        path = smooth([(260, H + M, 's'), (520, 1600), (640, 1350), (700, 1240, 's'), (716, 1240, 's'), (700, 1350), (780, 1600), (980, H + M, 's')])
        c.drawPath(path, lin((0, 1240), (0, H), [(60, 70, 100), (36, 42, 66)]))
    sc.static(0.5, road)

    def walkers(c, t):
        group = [(-150, 'refugee', 1.0), (-40, 'refugee_w', 0.9), (70, 'refugee', 0.95), (170, 'refugee_w', 0.85), (-250, 'refugee', 0.8)]
        u = t * 0.018
        for i, (dx, kind, sz) in enumerate(group):
            uu = u + i * 0.015
            s_ = 1.0 - uu * 1.4
            y = 1820 - uu * 900
            x = 640 + dx * s_ + 60 * uu
            draw_figure(c, kind, x, y, 420 * s_ * sz, (8, 10, 18), walk=t * 3.6 + i, facing=1,
                        rimlight=(0.3, -1, (150, 170, 230), 150, 3))
        s_ = 1.0 - u * 1.4
        lx, ly = 640 + 70 * s_ + 0.24 * 420 * s_, 1820 - u * 900 - 0.5 * 420 * s_
        glow(c, lx, ly, 220 * s_, (255, 180, 90), 0.55 + 0.05 * math.sin(t * 9))
        c.drawCircle(lx, ly, 9 * s_, paint((255, 220, 160)))
    sc.anim(0.6, walkers)

    def cart(c):
        c.drawRect(skia.Rect.MakeLTRB(-60, 1720, 300, 1880), paint((10, 10, 18)))
        c.drawCircle(40, 1910, 80, paint((10, 10, 18), stroke=14))
        c.drawCircle(220, 1910, 80, paint((10, 10, 18), stroke=14))
        c.drawPath(smooth([(-60, 1720), (60, 1600), (240, 1610), (300, 1720)]), paint((14, 14, 24)))
    sc.static(0.9, cart, blur=3)
    return sc


# ============================================================ 8. famine

def scene_famine():
    sc = Scene()
    sc.grade = dict(sat=0.45, warm=0.02, contrast=1.1)
    sc.static(0.0, lambda c: sky(c, [(96, 92, 88), (140, 132, 120), (170, 160, 142)], [0, 0.5, 0.64]))
    cloud_layer(sc, 0.05, 51, (80, 78, 76), 0.9, 0, 1000, speed=12)
    village_layers(sc, 'famine', ruined=True)

    def crosses(c):
        for x, s in ((820, 1.0), (880, 0.8), (930, 0.9), (990, 0.7)):
            c.drawRect(skia.Rect.MakeLTRB(x - 4 * s, 1300 - 70 * s, x + 4 * s, 1300), paint((50, 44, 38)))
            c.drawRect(skia.Rect.MakeLTRB(x - 20 * s, 1300 - 56 * s, x + 20 * s, 1300 - 48 * s), paint((50, 44, 38)))
    sc.static(0.5, crosses)

    def tree(c):
        dead_tree(c, 760, 1560, 900, (34, 30, 28), seed=8, width=1.2)
    sc.static(0.62, tree)

    def crows(c, t):
        for i, (x, y) in enumerate(((610, 1060), (820, 980), (700, 900))):
            flap = math.sin(t * 9 + i * 2)
            fly = max(0, t - 2.2 - i * 0.4) * 150
            cx, cy = x - fly * 1.2, y - fly * 0.6
            c.drawOval(skia.Rect.MakeLTRB(cx - 16, cy - 8, cx + 16, cy + 8), paint((20, 18, 18)))
            if fly > 0:
                c.drawPath(poly([(cx - 4, cy), (cx - 34, cy - 24 * flap), (cx - 10, cy + 2)]), paint((20, 18, 18)))
                c.drawPath(poly([(cx + 4, cy), (cx + 34, cy - 24 * flap), (cx + 10, cy + 2)]), paint((20, 18, 18)))
    sc.anim(0.62, crows)

    def figure_(c):
        draw_figure(c, 'kneel', 380, 1660, 330, (34, 30, 28), facing=1)
        # broken stalks
        rng = np.random.default_rng(3)
        for _ in range(240):
            x = rng.uniform(-M, W + M)
            y = rng.uniform(1600, H + M)
            L = rng.uniform(30, 90) * (y / 1600)
            a = rng.uniform(-2.6, -0.5)
            c.drawLine(x, y, x + math.cos(a) * L, y + math.sin(a) * L * 0.4, paint((120, 104, 80), 200, stroke=3))
    sc.static(0.8, figure_)
    return sc


# ============================================================ 9. the great winter

def scene_winter():
    sc = Scene()
    sc.grade = dict(sat=0.8, warm=-0.15, contrast=1.08)
    sc.static(0.0, lambda c: sky(c, [(24, 34, 60), (70, 86, 120), (140, 150, 176)], [0, 0.5, 0.64]))
    cloud_layer(sc, 0.05, 61, (60, 70, 96), 0.8, 0, 1000, speed=16)
    chim = village_layers(sc, 'winter', snow=True)
    sc.anim(0.46, lambda c, t: smoke(c, chim[1][0], chim[1][1], t, color=(180, 186, 200), alpha=50))

    def fire_man(c, t):
        glow(c, 600, 1530, 520, (255, 140, 50), 0.45 + 0.06 * math.sin(t * 13))
        glow(c, 600, 1540, 140, (255, 190, 110), 0.35)
        draw_figure(c, 'huddled', 470, 1560, 260, (24, 24, 32), rimlight=(1, 0, (255, 170, 90), 220, 4))
        for k in range(3):
            flame(c, 580 + k * 24, 1556, 40 - k * 6, t, seed=k)
        c.drawLine(560, 1562, 640, 1550, paint((40, 26, 20), stroke=8))
    sc.anim(0.65, fire_man)

    def barrels(c):
        for x, y, s in ((90, 1980, 1.0), (330, 2050, 1.1), (1010, 2000, 1.0)):
            w, h = 230 * s, 300 * s
            c.drawPath(smooth([(x - w * 0.5, y - h, 's'), (x - w * 0.56, y - h * 0.5), (x - w * 0.5, y, 's'), (x + w * 0.5, y, 's'), (x + w * 0.56, y - h * 0.5), (x + w * 0.5, y - h, 's')]),
                       lin((x - w, 0), (x + w, 0), [(50, 36, 30), (110, 80, 60), (40, 28, 24)]))
            for k in (0.15, 0.45, 0.8):
                c.drawRect(skia.Rect.MakeLTRB(x - w * 0.55, y - h * k - 8, x + w * 0.55, y - h * k + 8), paint((40, 40, 46)))
            c.drawOval(skia.Rect.MakeLTRB(x - w * 0.52, y - h - 26, x + w * 0.52, y - h + 22), paint((230, 238, 250)))
            for k in range(7):
                ix = x - w * 0.45 + k * w * 0.15
                c.drawPath(poly([(ix - 7, y - h * 0.15 + 10), (ix, y - h * 0.15 + 50 + (k % 3) * 18), (ix + 7, y - h * 0.15 + 10)]), paint((210, 230, 250), 220))
    sc.static(0.95, barrels, blur=4)

    def snow(c, t):
        rng = np.random.default_rng(9)
        for i in range(420):
            depth = rng.uniform(0.2, 1.0)
            x = (rng.uniform(0, W) + t * (-40 - 90 * depth) + 30 * math.sin(t + i)) % (W + 40) - 20
            y = (rng.uniform(0, H) + t * (60 + 220 * depth)) % (H + 40) - 20
            r = 1.2 + depth * 4.5
            c.drawCircle(x, y, r, paint((236, 242, 255), int(120 + 120 * depth), blur=depth * 2.2 if depth > 0.8 else 0))
    sc.screen = snow
    return sc


# ============================================================ 10. funeral cortege at night

def scene_funeral():
    sc = Scene()
    sc.grade = dict(sat=0.9, warm=0.05, contrast=1.14)

    def back(c):
        sky(c, [(4, 6, 14), (14, 16, 32), (40, 36, 54)], [0, 0.5, 0.64])
        stars(c, 120, 11, 900)
    sc.static(0.0, back)
    cloud_layer(sc, 0.05, 71, (30, 30, 46), 0.85, 0, 1000, speed=8)

    def city(c):
        hill(c, -M, W + M, 1180, 70, 3, (20, 20, 32))
        # basilica with towers
        bx = 760
        c.drawRect(skia.Rect.MakeLTRB(bx - 200, 900, bx + 200, 1190), paint((16, 16, 28)))
        c.drawRect(skia.Rect.MakeLTRB(bx - 220, 700, bx - 110, 1190), paint((16, 16, 28)))
        c.drawPath(poly([(bx - 230, 700), (bx - 165, 470), (bx - 100, 700)]), paint((16, 16, 28)))
        c.drawRect(skia.Rect.MakeLTRB(bx + 110, 740, bx + 220, 1190), paint((16, 16, 28)))
        c.drawCircle(bx, 980, 50, paint((70, 50, 40)))
        for x in range(-300, 500, 90):
            c.drawRect(skia.Rect.MakeLTRB(x, 1080 - (x % 70), x + 70, 1190), paint((18, 18, 30)))
        c.drawRect(skia.Rect.MakeLTRB(-M, 1186, W + M, H + M), paint((14, 14, 22)))
    sc.static(0.2, city, blur=1.2)

    def road(c):
        c.drawRect(skia.Rect.MakeLTRB(-M, 1300, W + M, 1520), lin((0, 1300), (0, 1520), [(30, 26, 30), (50, 40, 40)]))
    sc.static(0.5, road)

    def cortege(c, t):
        base = 1480
        x0 = -180 + t * 40
        for i in range(4):
            horse(c, x0 + 560 + (i % 2) * 40 + (i // 2) * 190, base - (i % 2) * 8, 230, (8, 8, 10), phase=t * 4 + i, facing=1)
            c.drawPath(smooth([(x0 + 600 + (i // 2) * 190, base - 240), (x0 + 610 + (i // 2) * 190, base - 300), (x0 + 620 + (i // 2) * 190, base - 240)]), paint((10, 10, 12)))
        # hearse
        c.drawRect(skia.Rect.MakeLTRB(x0 + 120, base - 330, x0 + 520, base - 90), paint((6, 6, 8)))
        c.drawRect(skia.Rect.MakeLTRB(x0 + 100, base - 360, x0 + 540, base - 320), paint((10, 10, 12)))
        for k in range(5):
            px = x0 + 120 + k * 100
            c.drawPath(smooth([(px - 14, base - 360), (px - 10, base - 430), (px, base - 460), (px + 10, base - 430), (px + 14, base - 360)]), paint((14, 12, 14)))
        c.drawPath(smooth([(x0 + 180, base - 310), (x0 + 320, base - 330), (x0 + 460, base - 310)], closed=False), paint((150, 120, 60), 160, stroke=4))
        for wx in (x0 + 180, x0 + 460):
            c.drawCircle(wx, base - 70, 66, paint((6, 6, 8), stroke=12))
        # torch bearers
        for k in range(7):
            tx = x0 - 300 + k * 230 + (k % 2) * 40
            draw_figure(c, 'torch', tx, base + 20, 250, (10, 9, 10), walk=t * 4 + k, facing=1)
            fx, fy = tx + 0.205 * 250, base + 20 - 1.2 * 250
            glow(c, fx, fy, 260, (255, 150, 60), 0.4 + 0.06 * math.sin(t * 13 + k))
            flame(c, fx, fy + 6, 22, t, seed=k)
    sc.anim(0.55, cortege)

    def crowd(c, t):
        rng = np.random.default_rng(12)
        kinds = ['default', 'woman', 'cheer', 'default', 'woman', 'default', 'cheer', 'default', 'woman']
        for i, kind in enumerate(kinds):
            x = -120 + i * 150 + rng.uniform(-30, 30)
            h = rng.uniform(430, 520)
            bob = 6 * math.sin(t * 2 + i) if kind == 'cheer' else 0
            draw_figure(c, kind, x, 2160 + bob, h, (6, 6, 8), facing=1 if i % 3 else -1, rimlight=(0.3, -1, (255, 160, 80), 150, 4))
    sc.anim(0.92, crowd)
    return sc


# ============================================================ 11. outro: sunset, Versailles on the horizon

def scene_outro():
    sc = Scene()
    sc.grade = dict(sat=1.1, warm=0.14, contrast=1.08)
    SUN = (720, 1150)

    def back(c):
        sky(c, [(50, 30, 70), (170, 80, 80), (255, 150, 80), (255, 200, 120)], [0, 0.35, 0.56, 0.62])
        glow(c, *SUN, 900, (255, 150, 70), 0.55)
        c.drawCircle(*SUN, 105, paint((255, 232, 190)))
    sc.static(0.0, back)
    cloud_layer(sc, 0.05, 81, (130, 60, 80), 0.6, 300, 1000, lit=(255, 170, 110), speed=6)
    sc.anim(0.08, lambda c, t: god_rays(c, SUN[0], SUN[1], 20, 1200, (255, 190, 110), 0.08, t))

    def horizon(c):
        palace(c, 430, 1000, 1200, 70, (70, 36, 40), (60, 30, 34), (255, 200, 110), lit_amt=1.0, n_bays=30, statues=False)
        c.drawRect(skia.Rect.MakeLTRB(-M, 1198, W + M, H + M), paint((120, 66, 40)))
    sc.static(0.15, horizon, blur=1)

    def wheat(c, t):
        rng = np.random.default_rng(14)
        c.drawRect(skia.Rect.MakeLTRB(-M, 1240, W + M, H + M), lin((0, 1240), (0, H + M), [(200, 130, 60), (90, 50, 26)]))
        for i in range(900):
            y = rng.uniform(1240, H + M)
            k = (y - 1240) / (H + M - 1240)
            x = rng.uniform(-M, W + M)
            L = 12 + k * 120
            sway = math.sin(t * 1.8 + x * 0.01) * L * 0.25
            col_ = mix((255, 200, 110), (120, 70, 30), k * 0.6 + rng.uniform(0, 0.3))
            c.drawLine(x, y, x + sway, y - L, paint(col_, 220, stroke=1 + k * 3))
    sc.anim(0.6, wheat)

    def peasant(c):
        draw_figure(c, 'peasant', 330, 2150, 1150, (28, 16, 14), facing=1, rimlight=(1, -0.3, (255, 190, 120), 230, 6))
    sc.static(0.95, peasant)
    return sc


BUILDERS = {
    'king': scene_king, 'village': scene_village, 'taxes': scene_taxes, 'versailles': scene_versailles, 'bread': scene_bread,
    'war': scene_war, 'exile': scene_exile, 'famine': scene_famine, 'winter': scene_winter, 'funeral': scene_funeral, 'outro': scene_outro,
}
