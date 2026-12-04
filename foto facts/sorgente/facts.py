#!/usr/bin/env python3
"""Five history fact cards (1080x1350, Instagram 4:5). Usage: python3 facts.py [outdir]"""
import math
import os
import sys

import numpy as np
import skia

from kit import col, paint, lin, poly, smooth, glow, fbm

W, H = 1080, 1350
FK = skia.Typeface.MakeFromFile('/usr/share/fonts/opentype/inter/Inter-Black.otf')
FB = skia.Typeface.MakeFromFile('/usr/share/fonts/opentype/inter/Inter-Bold.otf')
FR = skia.Typeface.MakeFromFile('/usr/share/fonts/opentype/inter/Inter-Regular.otf') or FB
FS = skia.Typeface.MakeFromFile('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf')
FSB = skia.Typeface.MakeFromFile('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf')
GOLD = (236, 186, 90)
INK = (24, 22, 30)


def text(c, s, x, y, size, color=(255, 255, 255), face=None, align='left', alpha=255):
    f = skia.Font(face or FB, size)
    w = f.measureText(s)
    x0 = x - w / 2 if align == 'center' else x - w if align == 'right' else x
    c.drawTextBlob(skia.TextBlob.MakeFromString(s, f), x0, y, paint(color, alpha))
    return w


def wrap(c, s, x, y, size, maxw, color=(255, 255, 255), face=None, lh=1.32, align='left', hl=()):
    """Word-wrap; words in `hl` drawn in gold."""
    f = skia.Font(face or FB, size)
    lines, cur = [], []
    for w in s.split():
        if f.measureText(' '.join(cur + [w])) > maxw and cur:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    lines.append(cur)
    sp = f.measureText(' ')
    for i, ln in enumerate(lines):
        tw = f.measureText(' '.join(ln))
        xx = x - tw / 2 if align == 'center' else x
        for w in ln:
            colr = GOLD if w.strip('.,:;!?"\'').lower() in hl else color
            c.drawTextBlob(skia.TextBlob.MakeFromString(w, f), xx, y + i * size * lh, paint(colr))
            xx += f.measureText(w) + sp
    return y + len(lines) * size * lh


def background(c, top, bottom, seed):
    c.drawRect(skia.Rect.MakeWH(W, H), lin((0, 0), (0, H), [top, bottom]))
    n = fbm(H // 6, W // 6, 5, 40, seed)
    img = np.zeros((H // 6, W // 6, 4), np.uint8)
    img[..., :3] = 255
    img[..., 3] = (np.abs(n - 0.5) * 60).astype(np.uint8)
    im = skia.Image.fromarray(np.ascontiguousarray(img), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
    c.save()
    c.scale(6, 6)
    c.drawImage(im, 0, 0, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=0.25))
    c.restore()
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial((W / 2, H * 0.45), W * 0.95, [col(0, 0, 0, 0), col(0, 0, 0, 0), col(0, 0, 0, 150)], [0, 0.55, 1]))
    c.drawRect(skia.Rect.MakeWH(W, H), p)


def frame(c, n, topic):
    c.drawRect(skia.Rect.MakeLTRB(28, 28, W - 28, H - 28), paint(GOLD, 120, stroke=2))
    # header
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(64, 66, 190, 52), 26, 26), paint(GOLD))
    text(c, f'FACT {n}/5', 159, 102, 26, INK, FK, 'center')
    text(c, topic.upper(), W - 64, 102, 24, (230, 220, 200), FB, 'right')
    # footer
    c.drawLine(64, H - 110, W - 64, H - 110, paint((255, 255, 255), 50, stroke=2))
    text(c, 'Save it · Share it · Follow for more history', 64, H - 66, 24, (200, 194, 180), FB)
    text(c, '→', W - 64, H - 64, 40, GOLD, FK, 'right')


def headline(c, lines, y, size=88, hl=()):
    for i, ln in enumerate(lines):
        f = skia.Font(FK, size)
        x = 64
        for w in ln.split(' '):
            colr = GOLD if w in hl else (255, 255, 255)
            c.drawTextBlob(skia.TextBlob.MakeFromString(w, f), x, y + i * size * 1.06, paint(colr))
            x += f.measureText(w + ' ')
    return y + len(lines) * size * 1.06


def surface():
    return skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))


# ------------------------------------------------------------------ 1. Louis XIV, 72 years
def card1():
    s = surface()
    c = s.getCanvas()
    background(c, (30, 26, 60), (10, 8, 20), 1)
    frame(c, 1, 'Versailles · Louis XIV')
    y = headline(c, ['He became king', 'at 4 years old.'], 250, 86, hl=('4',))
    # timeline 1643 -> 1715
    cx, cy = W / 2, 690
    glow(c, cx, cy, 420, (255, 190, 90), 0.35)
    text(c, '72', cx, cy + 90, 300, GOLD, FK, 'center')
    text(c, 'YEARS ON THE THRONE', cx, cy + 150, 34, (255, 255, 255), FK, 'center')
    # crown
    k = 1.0
    path = poly([(cx - 110, cy - 150), (cx - 120, cy - 250), (cx - 60, cy - 190), (cx, cy - 280), (cx + 60, cy - 190), (cx + 120, cy - 250), (cx + 110, cy - 150)])
    c.drawPath(path, paint(GOLD))
    c.drawRect(skia.Rect.MakeLTRB(cx - 112, cy - 158, cx + 112, cy - 130), paint((200, 150, 60)))
    for x_ in (cx - 120, cx, cx + 120):
        c.drawCircle(x_, cy - (252 if x_ != cx else 282), 13, paint((255, 236, 190)))
    for x_, cl in ((cx - 50, (200, 40, 50)), (cx, (50, 90, 200)), (cx + 50, (40, 150, 90))):
        c.drawCircle(x_, cy - 144, 9, paint(cl))
    # bar
    by = 960
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(110, by, W - 110, by + 16), 8, 8), paint((255, 255, 255), 50))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(110, by, W - 110, by + 16), 8, 8), lin((110, 0), (W - 110, 0), [(200, 150, 60), GOLD]))
    for x_, lab, sub in ((110, '1643', 'age 4'), (W - 110, '1715', 'age 76')):
        c.drawCircle(x_, by + 8, 16, paint((255, 236, 190)))
        text(c, lab, x_, by + 70, 40, (255, 255, 255), FK, 'center')
        text(c, sub, x_, by + 106, 26, (200, 194, 180), FB, 'center')
    wrap(c, 'The longest reign of any monarch in European history. He outlived his son and his grandson: his heir was his 5-year-old great-grandson, Louis XV.',
         64, 1130, 31, W - 128, (230, 226, 216), FB, hl=('longest', 'great-grandson,'))
    return s


# ------------------------------------------------------------------ 2. Hall of Mirrors, 357 mirrors
def card2():
    s = surface()
    c = s.getCanvas()
    background(c, (60, 40, 20), (16, 10, 6), 2)
    frame(c, 2, 'Versailles')
    headline(c, ['The Hall of Mirrors', 'has 357 mirrors.'], 250, 78, hl=('357',))
    # 17 arches x 21 panes
    x0, y0, aw, gap = 90, 470, 44, 10
    for a in range(17):
        x = x0 + a * (aw + gap)
        c.drawPath(smooth([(x, 830, 's'), (x, 520), (x + aw / 2, 470), (x + aw, 520), (x + aw, 830, 's')]), paint(GOLD))
        c.save()
        c.clipPath(smooth([(x + 4, 826, 's'), (x + 4, 522), (x + aw / 2, 476), (x + aw - 4, 522), (x + aw - 4, 826, 's')]), doAntiAlias=True)
        for r in range(7):
            for q in range(3):
                px, py = x + 4 + q * (aw - 8) / 3, 476 + r * 50
                sh = 150 + 60 * math.sin(a * 0.7 + r * 0.9 + q)
                c.drawRect(skia.Rect.MakeXYWH(px + 1, py + 1, (aw - 8) / 3 - 2, 48), lin((px, py), (px + 14, py + 48), [(sh, sh, sh + 10), (sh * 0.7, sh * 0.7, sh * 0.75)]))
        c.restore()
    glow(c, W / 2, 640, 500, (255, 220, 160), 0.25)
    text(c, '17 arches  ×  21 mirrors  =  357', W / 2, 900, 40, (255, 255, 255), FK, 'center')
    wrap(c, 'Mirrors were a Venetian luxury. Minister Colbert lured glassmakers away from Venice to Paris, and every one of these mirrors was made in France: proof that French glass could rival Murano.',
         64, 1010, 31, W - 128, (230, 226, 216), FB, hl=('venetian', 'france:', 'murano.'))
    return s


# ------------------------------------------------------------------ 3. Bastille, 7 prisoners
def card3():
    s = surface()
    c = s.getCanvas()
    background(c, (40, 40, 46), (12, 12, 14), 3)
    frame(c, 3, 'July 14, 1789')
    headline(c, ['They stormed the', 'Bastille to free…', '7 prisoners.'], 240, 80, hl=('7',))
    # fortress silhouette
    bx, by = W / 2, 900
    c.drawRect(skia.Rect.MakeLTRB(bx - 300, by - 200, bx + 300, by), paint((70, 70, 76)))
    for k in range(4):
        x = bx - 300 + k * 200
        c.drawRect(skia.Rect.MakeLTRB(x - 42, by - 260, x + 42, by), paint((84, 84, 92)))
        for m in range(4):
            c.drawRect(skia.Rect.MakeXYWH(x - 42 + m * 24, by - 280, 14, 22), paint((84, 84, 92)))
    c.drawRect(skia.Rect.MakeLTRB(bx - 300, by - 200, bx + 300, by), paint((40, 40, 44), stroke=4))
    # 7 prisoners in the gate light
    glow(c, bx, by - 70, 260, (255, 200, 120), 0.5)
    c.drawPath(smooth([(bx - 70, by, 's'), (bx - 70, by - 90), (bx, by - 140), (bx + 70, by - 90), (bx + 70, by, 's')]), paint((255, 214, 150)))
    for i in range(7):
        x = bx - 255 + i * 85
        y = by + 120
        c.drawCircle(x, y - 70, 18, paint((240, 230, 210)))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x - 22, y - 48, x + 22, y + 10), 10, 10), paint((240, 230, 210)))
    text(c, '4 forgers  ·  2 declared insane  ·  1 count', W / 2, by + 200, 34, GOLD, FK, 'center')
    wrap(c, 'The crowd was really after the 250 barrels of gunpowder stored inside. The prisoners were almost an afterthought.',
         64, 1180, 31, W - 128, (230, 226, 216), FB, hl=('gunpowder',))
    return s


# ------------------------------------------------------------------ 4. Louis XVI's diary: "Rien."
def card4():
    s = surface()
    c = s.getCanvas()
    background(c, (24, 34, 56), (8, 10, 18), 4)
    frame(c, 4, 'The Revolution')
    headline(c, ['July 14, 1789.', "The king's diary", 'says one word:'], 240, 80, hl=('one',))
    x, y, w, h = 150, 560, 780, 470
    c.save()
    c.rotate(-3, W / 2, y + h / 2)
    c.drawRect(skia.Rect.MakeXYWH(x + 14, y + 18, w, h), paint((0, 0, 0), 120, blur=14))
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), lin((x, y), (x, y + h), [(246, 236, 212), (226, 210, 176)]))
    for k in range(9):
        c.drawLine(x + 40, y + 110 + k * 40, x + w - 40, y + 110 + k * 40, paint((180, 170, 150), 150, stroke=1.5))
    c.drawLine(x + 110, y, x + 110, y + h, paint((200, 120, 110), 150, stroke=2))
    text(c, 'Mardi 14', x + 140, y + 80, 44, (80, 60, 50), FS)
    text(c, 'Rien.', x + w / 2 + 40, y + 300, 170, (40, 30, 70), FS, 'center')
    c.restore()
    wrap(c, '"Rien" means "nothing". Louis XVI used the diary mostly to log his hunts, and on July 14 he caught nothing. That same day, Paris took the Bastille.',
         64, 1130, 31, W - 128, (230, 226, 216), FB, hl=('"nothing".', 'hunts,'))
    return s


# ------------------------------------------------------------------ 5. "Refugee" and the Huguenots
def card5():
    s = surface()
    c = s.getCanvas()
    background(c, (20, 46, 52), (6, 14, 16), 5)
    frame(c, 5, 'The Huguenots')
    headline(c, ['The word', '"refugee" was', 'invented for them.'], 240, 82, hl=('"refugee"',))
    x, y, w, h = 110, 590, 860, 380
    c.drawRect(skia.Rect.MakeXYWH(x + 12, y + 16, w, h), paint((0, 0, 0), 110, blur=12))
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), lin((x, y), (x, y + h), [(246, 236, 212), (226, 210, 176)]))
    c.drawRect(skia.Rect.MakeXYWH(x + 14, y + 14, w - 28, h - 28), paint((150, 120, 80), 180, stroke=2))
    text(c, 'refugee', x + 60, y + 130, 96, (40, 30, 24), FSB)
    text(c, '/ˌrɛfjʊˈdʒiː/  noun', x + 64, y + 190, 32, (120, 90, 60), FS)
    wrap(c, 'From French réfugié, "one who has taken refuge". First used in English in the 1680s for the Huguenots fleeing France.',
         x + 64, y + 250, 30, w - 128, (60, 44, 34), FS)
    wrap(c, 'In 1685 Louis XIV banned Protestantism. About 200,000 French Protestants fled to the Dutch Republic, England, Switzerland and Brandenburg-Prussia.',
         64, 1080, 31, W - 128, (230, 226, 216), FB, hl=('200,000',))
    return s


CARDS = [card1, card2, card3, card4, card5]
NAMES = ['01_louis_xiv_72_years', '02_hall_of_mirrors_357', '03_bastille_7_prisoners', '04_louis_xvi_rien', '05_refugee_huguenots']

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    os.makedirs(out, exist_ok=True)
    for fn, name in zip(CARDS, NAMES):
        img = fn().makeImageSnapshot()
        img.save(os.path.join(out, name + '.png'), skia.kPNG)
        print('ok', name)
