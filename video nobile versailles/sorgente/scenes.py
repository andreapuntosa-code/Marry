"""Scenes for 'POV: you're a nobleman at Versailles'. Layered 2.5D scenes plus two true-perspective
fly-through galleries (corridor, Hall of Mirrors) drawn frame by frame."""
import math

import cv2
import numpy as np
import skia

from kit import *  # noqa: F401,F403
from kit import W, H, M, LW, LH

GOLD = (236, 186, 90)
GOLD_D = (150, 104, 40)


class Layer:
    def __init__(self, d, img=None, dyn=None):
        self.d, self.img, self.dyn = d, img, dyn


class Scene:
    def __init__(self):
        self.layers = []
        self.screen = None
        self.grade = dict(sat=1.0, warm=0.0, contrast=1.0)

    def static(self, d, draw, blur=0.0, dyn=None):
        s = skia.Surface.MakeRaster(skia.ImageInfo.Make(LW, LH, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
        c = s.getCanvas()
        c.clear(0)
        c.translate(M, M)
        draw(c)
        img = s.makeImageSnapshot()
        if blur > 0:
            a = cv2.GaussianBlur(img.toarray(), (0, 0), blur)
            img = skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)
        self.layers.append(Layer(d, img, dyn))

    def anim(self, d, dyn):
        self.layers.append(Layer(d, None, dyn))


def fill_all(c, p):
    c.drawRect(skia.Rect.MakeLTRB(-M, -M, W + M, H + M), p)


def dust_motes(color=(255, 226, 170), n=80, seed=1):
    def f(c, t):
        rng = np.random.default_rng(seed)
        for i in range(n):
            x = (rng.uniform(0, W) + t * rng.uniform(-10, 10) + 15 * math.sin(t * 0.5 + i)) % W
            y = (rng.uniform(0, H) - t * rng.uniform(4, 16)) % H
            c.drawCircle(x, y, rng.uniform(1, 3.2), paint(color, int(rng.uniform(30, 120)), blend=skia.BlendMode.kPlus))
    return f


def gilded_panels(c, x0, x1, y0, y1, wall, n=4):
    c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), paint(wall))
    w = (x1 - x0) / n
    for i in range(n):
        r = skia.Rect.MakeLTRB(x0 + i * w + 24, y0 + 40, x0 + (i + 1) * w - 24, y1 - 40)
        c.drawRect(r, paint(GOLD, 200, stroke=5))
        r2 = skia.Rect.MakeLTRB(r.left() + 16, r.top() + 16, r.right() - 16, r.bottom() - 16)
        c.drawRect(r2, paint(GOLD_D, 160, stroke=2))
        c.drawCircle(r.centerX(), r.top() + 50, 18, paint(GOLD, 200, stroke=3))


def candle(c, x, y, s, t, seed=0, glow_r=None):
    c.drawRect(skia.Rect.MakeLTRB(x - s * 0.22, y, x + s * 0.22, y + s * 2.2), paint((236, 226, 200)))
    glow(c, x, y - s * 0.6, glow_r or s * 12, (255, 170, 70), 0.33 + 0.05 * math.sin(t * 11 + seed))
    flame(c, x, y, s, t, seed)


def chandelier(c, x, y, s, t, alpha=1.0):
    c.drawLine(x, y - s * 3, x, y, paint(GOLD_D, int(220 * alpha), stroke=max(1, s * 0.06)))
    c.drawOval(skia.Rect.MakeLTRB(x - s * 0.25, y - s * 0.2, x + s * 0.25, y + s * 0.6), paint(GOLD, int(230 * alpha)))
    glow(c, x, y + s * 0.1, s * 3.2, (255, 200, 120), 0.35 * alpha)
    for k in range(7):
        a = k / 7 * 2 * math.pi
        cx_, cy_ = x + math.cos(a) * s * 0.9, y + math.sin(a) * s * 0.25 + s * 0.15
        c.drawLine(x, y + s * 0.2, cx_, cy_, paint(GOLD, int(200 * alpha), stroke=max(1, s * 0.05)))
        c.drawCircle(cx_, cy_ - s * 0.12, max(1, s * 0.07), paint((255, 236, 190), int(255 * alpha)))
        glow(c, cx_, cy_ - s * 0.12, s * 0.5, (255, 210, 140), 0.5 * alpha)
    # crystal drops sparkle
    for k in range(10):
        a = k / 10 * 2 * math.pi + t * 0.3
        sp = 0.5 + 0.5 * math.sin(t * 5 + k * 1.7)
        c.drawCircle(x + math.cos(a) * s * 0.55, y + s * 0.45 + math.sin(a) * s * 0.12, max(0.8, s * 0.04), paint((255, 255, 255), int(200 * sp * alpha)))


# =============================================================== perspective gallery engine

class Gallery:
    def __init__(self, **kw):
        self.__dict__.update(dict(L=5.2, eye=1.7, ceil=12.0, bay=4.6, nb=18, f=760.0, cx=540.0, cy=930.0,
                                  speed=1.8, zmax=60.0, fog=(220, 200, 170), people=[], chand=True, kind='mirrors'))
        self.__dict__.update(kw)

    def P(self, X, Y, Z):
        return (self.cx + self.f * X / Z, self.cy + self.f * Y / Z)

    def fogc(self, rgb, Z, k=1.0):
        a = min(1.0, (Z / self.zmax) ** 0.8 * k)
        return mix(rgb, self.fog, a)

    def quad(self, c, pts3, rgb, Z, a=255):
        c.drawPath(poly([self.P(*p) for p in pts3]), paint(self.fogc(rgb, Z), a))

    def wall_arch(self, X, z0, z1, y_bot, y_top):
        """Arched opening on a side wall (plane X), between depths z0<z1, from y_bot (down) to y_top (up, negative)."""
        pts = [(X, y_bot, z0), (X, y_top + (z1 - z0) / 2, z0)]
        zc, r = (z0 + z1) / 2, (z1 - z0) / 2
        for k in range(1, 12):
            a = math.pi - math.pi * k / 12
            pts.append((X, y_top + r - math.sin(a) * r, zc + math.cos(a) * r))
        pts += [(X, y_top + r, z1), (X, y_bot, z1)]
        return pts

    def draw(self, c, t):
        cz = self.speed * t
        L, e, top = self.L, self.eye, -(self.ceil - self.eye)
        Zfar = self.zmax
        # end wall (bright)
        ew = [(-L, e, Zfar), (L, e, Zfar), (L, top, Zfar), (-L, top, Zfar)]
        c.drawPath(poly([self.P(*p) for p in ew]), paint(self.fog))
        x0, y0 = self.P(0, -1.0, Zfar)
        glow(c, x0, y0, 420, (255, 240, 210), 0.6)
        k0 = int(cz // self.bay)
        for k in range(k0 + self.nb, k0 - 1, -1):
            za, zb = k * self.bay - cz, (k + 1) * self.bay - cz
            if zb <= 0.35 or za >= Zfar:
                continue
            self.za_raw = za
            za = max(za, 0.35)
            zb = min(zb, Zfar)
            zm = (za + zb) / 2
            if self.kind == 'mirrors':
                self.bay_mirrors(c, k, za, zb, zm, L, e, top, t)
            else:
                self.bay_corridor(c, k, za, zb, zm, L, e, top, t)
        # objects far -> near
        objs = []
        for p in self.people:
            Z = p['z'] - cz + p.get('vz', 0) * t
            if 0.8 < Z < Zfar:
                objs.append((Z, 'p', p))
        if self.chand:
            for k in range(k0, k0 + self.nb):
                Z = (k + 0.5) * self.bay - cz
                if 0.8 < Z < Zfar:
                    objs.append((Z, 'c', k))
        for Z, kind, o in sorted(objs, key=lambda q: -q[0]):
            s = self.f / Z
            if kind == 'c':
                x, y = self.P(0, top + 2.6, Z)
                chandelier(c, x, y, s * 0.9, t, alpha=1 - min(1, Z / Zfar) * 0.5)
                if self.kind == 'mirrors':
                    for side in (-1, 1):
                        x2, y2 = self.P(side * L * 0.62, top + 3.4, Z)
                        chandelier(c, x2, y2, s * 0.55, t + side, alpha=1 - min(1, Z / Zfar) * 0.5)
            else:
                X = o['x'] + o.get('vx', 0) * t
                bx, by = self.P(X, e, Z)
                colr = self.fogc((26, 22, 26), Z, 0.9)
                draw_figure(c, o['kind'], bx, by, s * o.get('h', 1.85), colr, walk=t * 4 * o.get('walk', 0) + o['z'], facing=o.get('face', 1),
                            bow=o.get('bow', 0.0), rimlight=(0, -1, self.fogc((255, 220, 160), Z), 150, max(1.0, s * 0.02)))

    # ---- Hall of Mirrors bay
    def bay_mirrors(self, c, k, za, zb, zm, L, e, top, t):
        par = (118, 76, 44) if k % 2 else (100, 64, 38)
        self.quad(c, [(-L, e, za), (L, e, za), (L, e, zb), (-L, e, zb)], par, zm)
        for xx in (-L * 0.5, 0, L * 0.5):
            c.drawLine(*self.P(xx, e, za), *self.P(xx, e, zb), paint(self.fogc((70, 44, 26), zm), 200, stroke=max(1, 2 * 760 / max(zm, 1) / 40)))
        # painted vault
        self.quad(c, [(-L, top, za), (L, top, za), (L, top, zb), (-L, top, zb)], (176, 120, 60), zm)
        self.quad(c, [(-L * 0.6, top, za + 0.4), (L * 0.6, top, za + 0.4), (L * 0.6, top, zb - 0.4), (-L * 0.6, top, zb - 0.4)],
                  (120, 110, 130) if k % 2 else (150, 96, 60), zm)
        c.drawPath(poly([self.P(*p) for p in [(-L * 0.6, top, za + 0.4), (L * 0.6, top, za + 0.4), (L * 0.6, top, zb - 0.4), (-L * 0.6, top, zb - 0.4)]]),
                   paint(self.fogc(GOLD, zm), stroke=max(1.5, 760 / zm * 0.06)))
        for side in (-1, 1):
            X = side * L
            self.quad(c, [(X, e, za), (X, e, zb), (X, top, zb), (X, top, za)], (226, 212, 196), zm)
            # gilded pilaster at the bay boundary
            self.quad(c, [(X, e, za), (X, e, za + 0.35), (X, top, za + 0.35), (X, top, za)], (196, 150, 120), zm)
            c.drawLine(*self.P(X, e, za + 0.17), *self.P(X, top, za + 0.17), paint(self.fogc(GOLD, zm), stroke=max(1, 760 / zm * 0.05)))
            if self.za_raw + 0.7 < 0.6:
                continue
            arch = self.wall_arch(X, za + 0.7, zb - 0.35, e - 0.3, -(8.0 - e))
            pts = [self.P(*p) for p in arch]
            if side < 0:     # windows: daylight
                c.drawPath(poly(pts), paint(self.fogc((236, 240, 244), zm * 0.5)))
                for yy in (1.0, -1.0, -3.0, -5.0):
                    c.drawLine(*self.P(X, yy, za + 0.7), *self.P(X, yy, zb - 0.35), paint(self.fogc((180, 170, 150), zm), stroke=max(1, 760 / zm * 0.04)))
                gx, gy = self.P(-L * 0.55, e, zm)
                glow(c, gx, gy, 760 / zm * 3.2, (255, 240, 210), 0.25)
            else:            # mirrors: silvery panes with a soft reflection of the windows
                c.drawPath(poly(pts), lin(pts[0], pts[len(pts) // 2], [self.fogc((150, 150, 156), zm), self.fogc((214, 214, 220), zm)]))
                for yy in (1.0, -1.0, -3.0, -5.0):
                    c.drawLine(*self.P(X, yy, za + 0.7), *self.P(X, yy, zb - 0.35), paint(self.fogc(GOLD_D, zm), stroke=max(1, 760 / zm * 0.03)))
                for zz in np.linspace(za + 0.9, zb - 0.5, 4):
                    c.drawLine(*self.P(X, e - 0.3, zz), *self.P(X, -(8.0 - e) + 1.0, zz), paint(self.fogc(GOLD_D, zm), stroke=max(1, 760 / zm * 0.03)))
                sp = 0.5 + 0.5 * math.sin(t * 3 + k)
                gx, gy = self.P(X, -2.0, zm)
                glow(c, gx, gy, 760 / zm * 1.2, (255, 250, 235), 0.18 * sp)
            c.drawPath(poly(pts), paint(self.fogc(GOLD, zm), stroke=max(1.5, 760 / zm * 0.08)))

    # ---- corridor bay
    def bay_corridor(self, c, k, za, zb, zm, L, e, top, t):
        n = 4
        for i in range(n):
            xa, xb = -L + 2 * L * i / n, -L + 2 * L * (i + 1) / n
            for j in range(2):
                z0, z1 = za + (zb - za) * j / 2, za + (zb - za) * (j + 1) / 2
                rgb = (210, 204, 192) if (i + j + k) % 2 else (40, 38, 40)
                self.quad(c, [(xa, e, z0), (xb, e, z0), (xb, e, z1), (xa, e, z1)], rgb, zm)
        self.quad(c, [(-L, top, za), (L, top, za), (L, top, zb), (-L, top, zb)], (214, 204, 186), zm)
        for side in (-1, 1):
            X = side * L
            self.quad(c, [(X, e, za), (X, e, zb), (X, top, zb), (X, top, za)], (200, 186, 160), zm)
            self.quad(c, [(X, e, za), (X, e, zb), (X, e - 0.9, zb), (X, e - 0.9, za)], (170, 150, 120), zm)
            if (k + (side > 0)) % 2 and self.za_raw + 0.8 > 0.6:
                door = [(X, e, za + 0.8), (X, e, zb - 0.8), (X, -0.9, zb - 0.8), (X, -0.9, za + 0.8)]
                self.quad(c, door, (90, 60, 40), zm)
                c.drawPath(poly([self.P(*p) for p in door]), paint(self.fogc(GOLD, zm), stroke=max(1, 760 / zm * 0.05)))
            elif not (k + (side > 0)) % 2:
                sx, sy = self.P(X * 0.97, -0.6, zm)
                s = 760 / zm
                c.drawRect(skia.Rect.MakeLTRB(sx - s * 0.05, sy, sx + s * 0.05, sy + s * 0.3), paint(self.fogc(GOLD, zm)))
                glow(c, sx, sy - s * 0.1, s * 1.4, (255, 180, 90), 0.35)
                flame(c, sx, sy, max(2, s * 0.08), t, seed=k)


# =============================================================== attic room (wake / night)

def attic(sc, night=False):
    win = (110, 140, 200) if night else (255, 214, 170)
    wall = (36, 34, 44) if night else (84, 66, 54)

    def back(c):
        fill_all(c, paint(wall))
        # sloping mansard ceiling
        c.drawPath(poly([(-M, -M), (W + M, -M), (W + M, 260), (-M, 640)]), paint(mix(wall, (0, 0, 0), 0.35)))
        for i in range(-3, 10):
            c.drawLine(i * 140, -M, i * 140 + 60, 600 - i * 30, paint(mix(wall, (0, 0, 0), 0.55), stroke=14))
        # dormer window with the morning (or moon) light
        c.drawRect(skia.Rect.MakeLTRB(600, 520, 880, 930), paint(mix(wall, (0, 0, 0), 0.5)))
        c.drawRect(skia.Rect.MakeLTRB(625, 545, 855, 905), lin((0, 545), (0, 905), [mix(win, (255, 255, 255), 0.3), win]))
        c.drawLine(740, 545, 740, 905, paint(mix(wall, (0, 0, 0), 0.6), stroke=10))
        c.drawLine(625, 720, 855, 720, paint(mix(wall, (0, 0, 0), 0.6), stroke=10))
        glow(c, 740, 720, 700, win, 0.35)
        # floorboards
        c.drawRect(skia.Rect.MakeLTRB(-M, 1420, W + M, H + M), lin((0, 1420), (0, H + M), [mix(wall, (40, 24, 14), 0.5), (14, 10, 8)]))
        for i in range(-12, 24):
            c.drawLine(540 + i * 30, 1420, 540 + i * 160, H + M, paint((10, 8, 6), 150, stroke=3))
        # light patch on the floor
        c.drawPath(poly([(600, 1430), (880, 1430), (1100, 1900), (520, 1900)]), paint(win, 50, blur=30, blend=skia.BlendMode.kPlus))
    sc.static(0.2, back)
    sc.anim(0.25, lambda c, t: god_rays(c, 740, 700, 9, 1400, win, 0.05 if night else 0.09, t, spread=0.9, start=math.pi * 0.55))

    def bed(c):
        c.drawPath(smooth([(-M, 900), (40, 820), (160, 1000), (120, 1500, 's'), (-M, 1500, 's')]), paint((90, 20, 26) if not night else (40, 14, 20)))
        c.drawRect(skia.Rect.MakeLTRB(-M, 1180, 520, 1470), paint((60, 40, 30)))
        c.drawPath(smooth([(-M, 1160), (100, 1120), (300, 1150), (500, 1140), (530, 1200), (500, 1260, 's'), (-M, 1260, 's')]),
                   paint((220, 210, 190) if not night else (120, 124, 150)))
        c.drawRect(skia.Rect.MakeLTRB(-M, 1460, 540, 1480), paint((40, 26, 20)))
    sc.static(0.45, bed)

    def table(c):
        c.drawRect(skia.Rect.MakeLTRB(760, 1260, 1000, 1290), paint((70, 46, 30)))
        c.drawRect(skia.Rect.MakeLTRB(780, 1290, 800, 1520), paint((50, 32, 22)))
        c.drawRect(skia.Rect.MakeLTRB(960, 1290, 980, 1520), paint((50, 32, 22)))
        # wig on its stand
        c.drawRect(skia.Rect.MakeLTRB(895, 1150, 905, 1260), paint((60, 40, 26)))
        c.drawPath(smooth([(900, 1030), (960, 1060), (975, 1150), (950, 1200), (850, 1200), (825, 1150), (840, 1060)]), paint((214, 208, 196) if not night else (130, 130, 150)))
        for k in range(6):
            c.drawCircle(840 + k * 25, 1180 + (k % 2) * 10, 16, paint((200, 194, 180) if not night else (120, 120, 140)))
    sc.static(0.62, table)
    return win


def scene_wake():
    sc = Scene()
    sc.grade = dict(sat=1.05, warm=0.1, contrast=1.08)
    win = attic(sc)
    sc.anim(0.5, lambda c, t: draw_figure(c, 'noble', 310, 1470, 620, (22, 16, 16), pose='sit', wig=False, facing=1,
                                           bow=-4 * math.sin(min(1, t / 3) * math.pi) - 3, rimlight=(1, -0.5, win, 200, 4)))

    def chair(c):
        c.drawRect(skia.Rect.MakeLTRB(820, 1500, 1160, 1560), paint((40, 26, 18)))
        c.drawRect(skia.Rect.MakeLTRB(1080, 1100, 1130, 2100), paint((40, 26, 18)))
        c.drawPath(smooth([(860, 1140), (1100, 1120), (1120, 1560), (900, 1600)]), paint((24, 30, 60)))      # coat
        c.drawLine(780, 2000, 1060, 1180, paint((200, 160, 80), stroke=16))                                        # sword
        c.drawCircle(1060, 1180, 26, paint((220, 176, 90)))
    sc.static(0.92, chair, blur=6)
    sc.screen = dust_motes()
    return sc


def scene_night():
    sc = Scene()
    sc.grade = dict(sat=0.95, warm=-0.05, contrast=1.1)
    win = attic(sc, night=True)
    sc.anim(0.5, lambda c, t: draw_figure(c, 'noble', 310, 1470, 620, (14, 12, 16), pose='sit', wig=False, facing=1, bow=22,
                                           rimlight=(1, -0.2, (255, 170, 90), 200, 4)))
    sc.anim(0.63, lambda c, t: candle(c, 800, 1210, 22, t, glow_r=500))
    sc.screen = dust_motes((255, 200, 140), 40, 3)
    return sc


# =============================================================== dressing

def scene_dress():
    sc = Scene()
    sc.grade = dict(sat=1.08, warm=0.08, contrast=1.06)

    def back(c):
        gilded_panels(c, -M, W + M, -M, 1450, (214, 202, 180), n=6)
        c.drawRect(skia.Rect.MakeLTRB(-M, 1440, W + M, H + M), lin((0, 1440), (0, H + M), [(120, 80, 50), (50, 32, 20)]))
        c.drawRect(skia.Rect.MakeLTRB(-260, 300, 60, 1380), paint((250, 244, 230)))
        glow(c, -100, 800, 900, (255, 236, 200), 0.4)
    sc.static(0.15, back, blur=1.5)

    def mirror(c):
        c.drawRect(skia.Rect.MakeLTRB(600, 300, 980, 1480), paint(GOLD))
        c.drawRect(skia.Rect.MakeLTRB(630, 330, 950, 1450), lin((600, 300), (980, 1480), [(200, 202, 206), (130, 134, 140), (190, 192, 196)]))
        c.drawCircle(790, 290, 60, paint(GOLD))
        draw_figure(c, 'noble', 800, 1440, 780, (70, 66, 70), facing=-1)
    sc.static(0.45, mirror)
    sc.anim(0.47, lambda c, t: draw_figure(c, 'default', 180, 1500, 700, (30, 24, 22), facing=1, walk=0.3 * math.sin(t)))
    sc.anim(0.55, lambda c, t: draw_figure(c, 'noble', 430, 1600, 900, (20, 18, 30), facing=1, rimlight=(-1, -0.3, (255, 236, 200), 230, 5)))

    def fg(c):
        c.drawRect(skia.Rect.MakeLTRB(860, 1650, W + M, H + M), paint((60, 36, 24)))
        c.drawOval(skia.Rect.MakeLTRB(900, 1600, 1100, 1700), paint((236, 230, 220)))
    sc.static(0.95, fg, blur=7)
    sc.screen = dust_motes()
    return sc


# =============================================================== fly-through galleries

def scene_corridor():
    sc = Scene()
    sc.grade = dict(sat=1.0, warm=0.06, contrast=1.08)
    rng = np.random.default_rng(4)
    people = []
    for i in range(26):
        toward = rng.random() < 0.5
        people.append(dict(x=rng.uniform(-1.2, 1.2), z=rng.uniform(4, 44), kind=rng.choice(['noble', 'noble', 'woman', 'default']),
                           face=1 if rng.random() < 0.5 else -1, vz=-0.9 if toward else 0.9, walk=1, h=rng.uniform(1.75, 1.95)))
    g = Gallery(kind='corridor', L=1.7, ceil=4.4, bay=3.2, nb=20, speed=1.5, zmax=60, fog=(255, 236, 200), people=people, chand=False)
    sc.anim(0.5, g.draw)
    sc.screen = dust_motes(n=50)
    return sc


def scene_mirrors():
    sc = Scene()
    sc.grade = dict(sat=1.1, warm=0.08, contrast=1.06)
    rng = np.random.default_rng(7)
    people = []
    for i in range(30):
        side = rng.choice([-1, 1])
        people.append(dict(x=side * rng.uniform(1.4, 3.8), z=rng.uniform(5, 55), kind=rng.choice(['noble', 'noble', 'woman']),
                           face=-side, bow=0.0, walk=0, h=rng.uniform(1.75, 1.95)))
    # the king walks toward us down the middle
    people.append(dict(x=0.0, z=38, vz=-0.6, kind='king', face=1, walk=1, h=1.9))
    g = Gallery(kind='mirrors', people=people, speed=1.7, zmax=64, fog=(244, 226, 196))
    sc.anim(0.5, g.draw)
    sc.screen = dust_motes((255, 236, 200), 70, 2)
    return sc


# =============================================================== the king's lever

def scene_lever():
    sc = Scene()
    sc.grade = dict(sat=1.1, warm=0.1, contrast=1.1)

    def back(c):
        fill_all(c, paint((110, 26, 30)))
        rng = np.random.default_rng(2)
        for _ in range(500):
            c.drawCircle(rng.uniform(-M, W + M), rng.uniform(300, 1500), 3, paint(GOLD, 120))
        # gilded ceiling with a painted sky and a sun
        c.drawRect(skia.Rect.MakeLTRB(-M, -M, W + M, 300), paint(GOLD_D))
        c.drawRect(skia.Rect.MakeLTRB(60, -M + 60, 1020, 230), lin((0, -M), (0, 230), [(110, 150, 200), (220, 210, 190)]))
        c.drawCircle(540, -120, 90, paint(GOLD))
        for k in range(16):
            a = k * math.pi / 8
            c.drawLine(540 + math.cos(a) * 100, -120 + math.sin(a) * 100, 540 + math.cos(a) * 170, -120 + math.sin(a) * 170, paint(GOLD, stroke=8))
        c.drawRect(skia.Rect.MakeLTRB(-M, 280, W + M, 330), paint(GOLD))
        for x in (40, 1040):
            c.drawRect(skia.Rect.MakeLTRB(x - 30, 330, x + 30, 1500), paint(GOLD))
        c.drawRect(skia.Rect.MakeLTRB(-M, 1480, W + M, H + M), paint((70, 40, 26)))
    sc.static(0.15, back)

    def bed(c):
        # canopy
        c.drawRect(skia.Rect.MakeLTRB(230, 420, 850, 520), paint(GOLD))
        for x in (230, 850):
            c.drawPath(smooth([(x - 60, 500), (x + 60, 500), (x + 70, 1350, 's'), (x - 70, 1350, 's')]), paint((150, 30, 34)))
        c.drawPath(smooth([(330, 380), (540, 300), (750, 380), (540, 420)]), paint((240, 236, 230)))     # plumes
        c.drawRect(skia.Rect.MakeLTRB(290, 520, 790, 1200), paint((130, 26, 30)))
    sc.static(0.3, bed)

    def king(c, t):
        rise = min(1, t / 3.0)
        draw_figure(c, 'king', 540, 1180 + (1 - rise) * 60, 540, (24, 14, 16), pose='sit', facing=1, rimlight=(-1, -0.6, (255, 220, 160), 220, 4))
        c.drawPath(smooth([(270, 1080), (540, 1040), (820, 1080), (830, 1260, 's'), (260, 1260, 's')]), paint((236, 230, 220)))
    sc.anim(0.32, king)

    def balustrade(c):
        c.drawRect(skia.Rect.MakeLTRB(-M, 1240, W + M, 1270), paint(GOLD))
        for i in range(-10, 40):
            x = i * 34
            c.drawPath(smooth([(x, 1270), (x + 10, 1310), (x + 4, 1360), (x + 12, 1420), (x, 1450), (x - 12, 1420), (x - 4, 1360), (x - 10, 1310)]), paint(GOLD))
        c.drawRect(skia.Rect.MakeLTRB(-M, 1450, W + M, 1480), paint(GOLD_D))
    sc.static(0.5, balustrade)

    def crowd(c, t):
        rng = np.random.default_rng(9)
        for i in range(9):
            x = -60 + i * 150 + rng.uniform(-30, 30)
            face = 1 if x < 540 else -1
            draw_figure(c, rng.choice(['noble', 'noble', 'woman']), x, 2140 + 4 * math.sin(t * 1.5 + i), rng.uniform(760, 880), (14, 10, 12),
                        facing=face, rimlight=(0, -1, (255, 200, 140), 170, 5))
    sc.anim(0.85, crowd)
    sc.screen = dust_motes()
    return sc


# =============================================================== the king's dinner

def scene_dinner():
    sc = Scene()
    sc.grade = dict(sat=1.05, warm=0.12, contrast=1.08)

    def back(c):
        gilded_panels(c, -M, W + M, -M, 1300, (60, 70, 60), n=5)
        for x in (150, 930):
            c.drawRect(skia.Rect.MakeLTRB(x - 120, 400, x + 120, 760), paint(GOLD))
            c.drawRect(skia.Rect.MakeLTRB(x - 100, 420, x + 100, 740), lin((0, 420), (0, 740), [(70, 50, 40), (30, 24, 20)]))
        c.drawRect(skia.Rect.MakeLTRB(-M, 1290, W + M, H + M), paint((60, 40, 26)))
    sc.static(0.15, back, blur=2)
    sc.anim(0.35, lambda c, t: draw_figure(c, 'king', 540, 1460, 560, (24, 16, 16), pose='sit', facing=1, rimlight=(0, -1, (255, 210, 150), 210, 4)))

    def table(c):
        c.drawRect(skia.Rect.MakeLTRB(160, 1220, 920, 1520), paint((206, 198, 184)))
        for i in range(20):
            c.drawLine(170 + i * 38, 1480, 175 + i * 38, 1530, paint((210, 200, 186), stroke=3))
        for x in (300, 540, 780):
            c.drawOval(skia.Rect.MakeLTRB(x - 70, 1196, x + 70, 1236), paint((200, 204, 210)))
            c.drawPath(smooth([(x - 40, 1210), (x, 1170), (x + 40, 1210)]), paint((150, 100, 60)))
        for x in (230, 850):
            c.drawRect(skia.Rect.MakeLTRB(x - 8, 1050, x + 8, 1220), paint(GOLD))
            c.drawRect(skia.Rect.MakeLTRB(x - 50, 1050, x + 50, 1062), paint(GOLD))
    sc.static(0.45, table)
    sc.anim(0.46, lambda c, t: [candle(c, x + dx, 1030, 14, t, seed=i * 3 + j, glow_r=180) for i, x in enumerate((230, 850)) for j, dx in enumerate((-45, 0, 45))])

    def watchers(c):
        draw_figure(c, 'noble', 60, 2160, 1100, (10, 8, 10), facing=1, rimlight=(1, -0.4, (255, 200, 140), 180, 6))
        draw_figure(c, 'woman', 1020, 2160, 1050, (10, 8, 10), facing=-1, rimlight=(-1, -0.4, (255, 200, 140), 180, 6))
    sc.static(0.9, watchers, blur=3)
    return sc


# =============================================================== gardens + royal hunt

def scene_gardens():
    sc = Scene()
    sc.grade = dict(sat=1.12, warm=0.06, contrast=1.06)
    sc.static(0.0, lambda c: fill_all(c, lin((0, -M), (0, H), [(70, 120, 200), (130, 170, 225), (220, 225, 230)], [0, 0.4, 0.62])))
    arr = clouds_image(LW + 600, 820, 31, (250, 250, 252), 0.9, (0.5, 0.8), (255, 255, 255))
    img = skia.Image.fromarray(np.ascontiguousarray(arr), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)
    sc.anim(0.05, lambda c, t: c.drawImage(img, -M - 300 + t * 10, 80))

    def pal(c):
        c.drawRect(skia.Rect.MakeLTRB(-M, 1060, W + M, 1140), paint((90, 120, 90)))
        palace(c, -M, W + M, 1150, 340, (226, 210, 182), (120, 110, 110), (150, 165, 185), lit_amt=1.0, n_bays=40)
    sc.static(0.4, pal, blur=0.6)

    def parterre(c):
        c.drawRect(skia.Rect.MakeLTRB(-M, 1150, W + M, H + M), lin((0, 1150), (0, 1700), [(214, 198, 170), (190, 172, 140)]))
        for row in range(4):
            y = 1190 + row * row * 30 + row * 40
            h = 22 + row * 16
            for i in range(-6, 16):
                x = i * 130 + (row % 2) * 65
                c.drawPath(smooth([(x, y), (x + 50, y - h * 0.4), (x + 100, y), (x + 50, y + h * 0.5)]), paint((52, 92, 50)))
        c.drawOval(skia.Rect.MakeLTRB(150, 1500, 930, 1700), paint((200, 190, 170)))
        c.drawOval(skia.Rect.MakeLTRB(175, 1515, 905, 1685), lin((0, 1515), (0, 1685), [(120, 160, 200), (70, 110, 150)]))
        c.drawRect(skia.Rect.MakeLTRB(500, 1520, 580, 1610), paint((200, 150, 60)))
        draw_figure(c, 'woman', 540, 1530, 150, (230, 176, 70))
    sc.static(0.65, parterre)

    def water(c, t):
        rng = np.random.default_rng(5)
        for j in range(5):
            jx = 260 + j * 140
            hgt = 260 if j == 2 else 150
            for k in range(26):
                u = (t * 1.3 + k / 26 + j * 0.17) % 1.0
                x = jx + rng.uniform(-1, 1) * 40 * u
                c.drawCircle(x, 1600 - hgt * 4 * u * (1 - u), 4 + 3 * u, paint((235, 245, 255), int(200 * (1 - u * 0.6))))
    sc.anim(0.66, water)

    def hunt(c, t):
        for i in range(3):
            x = -200 + i * 90 + t * 120
            horse(c, x, 1140, 70, (40, 30, 30), phase=t * 9 + i, facing=1)
            draw_figure(c, 'noble', x + 4, 1095, 50, (40, 30, 30), pose='sit')
    sc.anim(0.42, hunt)
    sc.anim(0.85, lambda c, t: draw_figure(c, 'noble', 860 - t * 30, 2120, 980, (20, 18, 30), walk=t * 3, facing=-1,
                                            rimlight=(1, -0.6, (255, 240, 210), 220, 5)))
    return sc


# =============================================================== card games at night

def card(c, x, y, ang, suit, rank):
    c.save()
    c.translate(x, y)
    c.rotate(ang)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-70, -100, 70, 100), 10, 10), paint((240, 236, 226)))
    red = suit in ('h', 'd')
    pc = (170, 30, 30) if red else (20, 20, 24)
    font = skia.Font(None, 34)
    c.drawString(rank, -58, -62, font, paint(pc))
    if suit == 'h':
        c.drawPath(smooth([(0, 40), (-40, 0), (-30, -30), (0, -14), (30, -30), (40, 0)]), paint(pc))
    elif suit == 'd':
        c.drawPath(poly([(0, -40), (32, 0), (0, 40), (-32, 0)]), paint(pc))
    else:
        c.drawPath(smooth([(0, -40), (40, 4), (20, 28), (0, 14), (-20, 28), (-40, 4)]), paint(pc))
        c.drawPath(poly([(-6, 10), (6, 10), (14, 40), (-14, 40)]), paint(pc))
    c.restore()


def scene_cards():
    sc = Scene()
    sc.grade = dict(sat=1.05, warm=0.12, contrast=1.15)

    def back(c):
        fill_all(c, paint((22, 16, 18)))
        for x in (120, 960):
            glow(c, x, 600, 400, (255, 170, 80), 0.3)
        for i, x in enumerate((240, 540, 840)):
            draw_figure(c, 'noble', x, 1300, 560, (30, 22, 22), pose='sit', facing=1 if i < 1 else -1, rimlight=(0, -1, (255, 190, 120), 180, 4))
    sc.static(0.25, back, blur=4)

    def table(c):
        c.drawPath(poly([(-M, 1180), (W + M, 1180), (W + M, H + M), (-M, H + M)]), lin((0, 1180), (0, H + M), [(30, 80, 50), (10, 36, 22)]))
        c.drawRect(skia.Rect.MakeLTRB(-M, 1170, W + M, 1190), paint(GOLD_D))
        for i, (s, r) in enumerate((('h', 'K'), ('s', 'A'), ('d', 'Q'), ('s', '7'), ('h', '10'))):
            card(c, 380 + i * 80, 1560 + abs(i - 2) * 14, -24 + i * 12, s, r)
        for x, y, n in ((760, 1500, 10), (860, 1560, 7), (800, 1640, 13), (200, 1480, 5)):
            for k in range(n):
                yy = y - k * 9
                c.drawOval(skia.Rect.MakeLTRB(x - 44, yy - 15, x + 44, yy + 15), paint((150, 104, 30)))
                c.drawOval(skia.Rect.MakeLTRB(x - 44, yy - 20, x + 44, yy + 10), paint((236, 186, 80)))
        c.drawPath(poly([(120, 1700), (420, 1680), (430, 1860), (110, 1880)]), paint((226, 214, 190)))       # an IOU
        for i in range(5):
            c.drawLine(150, 1730 + i * 26, 390, 1722 + i * 26, paint((60, 50, 40), 180, stroke=3))
    sc.static(0.7, table)

    def candelabra(c, t):
        c.drawRect(skia.Rect.MakeLTRB(1000, 1000, 1020, 1400), paint(GOLD))
        c.drawPath(smooth([(900, 1050), (1010, 1100), (1120, 1050)], closed=False), paint(GOLD, stroke=12))
        for i, x in enumerate((900, 1010, 1120)):
            candle(c, x, 980 - (i == 1) * 40, 18, t, seed=i, glow_r=300)
    sc.anim(0.6, candelabra)
    return sc


# =============================================================== the sword

def scene_sword():
    sc = Scene()
    sc.grade = dict(sat=1.05, warm=0.08, contrast=1.15)

    def back(c):
        fill_all(c, paint((40, 26, 20)))
        rng = np.random.default_rng(3)
        for _ in range(30):
            glow(c, rng.uniform(-200, W + 200), rng.uniform(200, 1400), rng.uniform(40, 120), (255, 200, 120), rng.uniform(0.2, 0.5))
    sc.static(0.1, back, blur=10)

    def bowing(c, t):
        k = min(1.0, max(0.0, (t - 1.5) / 1.2))
        draw_figure(c, 'noble', 360, 1350, 560, (26, 20, 20), facing=1, bow=45 * math.sin(k * math.pi / 2), rimlight=(0, -1, (255, 210, 150), 200, 4))
        draw_figure(c, 'king', 740, 1350, 600, (26, 20, 20), facing=-1, rimlight=(0, -1, (255, 210, 150), 200, 4))
    sc.anim(0.45, bowing)

    def sword(c):
        c.drawPath(smooth([(-M, 1300), (400, 1450), (700, 1700), (900, H + M, 's'), (-M, H + M, 's')]), paint((20, 24, 48)))     # coat
        for i in range(12):
            c.drawCircle(80 + i * 60, 1500 + i * 30, 12, paint(GOLD_D, 200))
        # scabbard + blade line
        c.drawPath(poly([(560, 1420), (600, 1390), (-M, 2300), (-M - 60, 2280)]), paint((16, 12, 12)))
        c.drawPath(poly([(160, 1950), (220, 1900), (150, 2000), (100, 2060)]), paint(GOLD))
        # hilt
        c.save()
        c.translate(600, 1400)
        c.scale(1.45, 1.45)
        c.translate(-600, -1400)
        c.drawPath(smooth([(560, 1420), (640, 1330), (720, 1380), (660, 1470)]), paint(GOLD))                  # shell guard
        c.drawPath(poly([(620, 1390), (650, 1360), (860, 1100), (830, 1080)]), paint((120, 90, 40)))           # grip
        for k in range(9):
            y0 = 1370 - k * 32
            c.drawLine(630 + k * 25, y0, 660 + k * 25, y0 - 20, paint(GOLD, stroke=4))
        c.drawOval(skia.Rect.MakeLTRB(830, 1040, 900, 1110), paint(GOLD))                                       # pommel
        c.drawPath(smooth([(700, 1380), (860, 1300), (880, 1150)], closed=False), paint(GOLD, stroke=10))       # knuckle bow
        c.restore()
    sc.static(0.95, sword)

    def glint(c, t):
        u = (t * 0.45) % 1.0
        x, y = 600 + u * 280, 1400 - u * 330
        glow(c, x, y, 70, (255, 240, 200), 0.8)
        c.drawLine(x - 40, y, x + 40, y, paint((255, 250, 230), 200, stroke=3, blend=skia.BlendMode.kPlus))
        c.drawLine(x, y - 40, x, y + 40, paint((255, 250, 230), 200, stroke=3, blend=skia.BlendMode.kPlus))
    sc.anim(0.95, glint)
    return sc


BUILDERS = {
    'wake': scene_wake, 'dress': scene_dress, 'corridor': scene_corridor, 'lever': scene_lever, 'mirrors': scene_mirrors,
    'dinner': scene_dinner, 'gardens': scene_gardens, 'cards': scene_cards, 'sword': scene_sword, 'night': scene_night,
}
