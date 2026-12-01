"""Drawing toolkit (skia): paths, gradients, silhouettes, buildings, nature."""
import math

import cv2
import numpy as np
import skia

W, H = 1080, 1920
M = 380                      # layer margin around the frame (camera moves never show edges)
LW, LH = W + 2 * M, H + 2 * M


def col(r, g, b, a=255):
    return skia.Color(int(max(0, min(255, r))), int(max(0, min(255, g))), int(max(0, min(255, b))), int(max(0, min(255, a))))


def hexc(h, a=255):
    h = h.lstrip('#')
    return col(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(lerp(a, b, t) for a, b in zip(c1, c2))


def paint(c=(255, 255, 255), a=255, stroke=0, cap=None, blur=0, blend=None):
    p = skia.Paint(AntiAlias=True, Color=col(*c[:3], a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(cap or skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if blend:
        p.setBlendMode(blend)
    return p


def lin(p0, p1, colors, pos=None):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([p0, p1], [col(*c) if len(c) == 4 else col(*c, 255) for c in colors], pos))
    return p


def rad(center, r, colors, pos=None, blend=None):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial(center, r, [col(*c) if len(c) == 4 else col(*c, 255) for c in colors], pos))
    if blend:
        p.setBlendMode(blend)
    return p


def poly(pts, closed=True):
    path = skia.Path()
    path.moveTo(*pts[0][:2])
    for p in pts[1:]:
        path.lineTo(*p[:2])
    if closed:
        path.close()
    return path


def smooth(pts, closed=True, k=1 / 6):
    P = [(float(p[0]), float(p[1])) for p in pts]
    sharp = [len(p) > 2 for p in pts]
    n = len(P)
    path = skia.Path()
    path.moveTo(*P[0])
    segs = n if closed else n - 1
    for i in range(segs):
        p0 = P[(i - 1) % n] if (closed or i > 0) else P[i]
        p1, p2 = P[i], P[(i + 1) % n]
        p3 = P[(i + 2) % n] if (closed or i + 2 < n) else p2
        c1 = p1 if sharp[i] else (p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k)
        c2 = p2 if sharp[(i + 1) % n] else (p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k)
        path.cubicTo(*c1, *c2, *p2)
    if closed:
        path.close()
    return path


def union(paths):
    out = skia.Path()
    for p in paths:
        out = skia.Op(out, p, skia.PathOp.kUnion_PathOp)
    return out


def shifted(path, dx, dy):
    p = skia.Path(path)
    p.offset(dx, dy)
    return p


def rim(path, lx, ly, w):
    n = math.hypot(lx, ly) or 1
    return skia.Op(path, shifted(path, -lx / n * w, -ly / n * w), skia.PathOp.kDifference_PathOp)


def transformed(path, sx, sy, tx, ty, flip=False):
    m = skia.Matrix()
    m.setScale(-sx if flip else sx, sy)
    m.postTranslate(tx, ty)
    p = skia.Path(path)
    p.transform(m)
    return p


# ---------------------------------------------------------------- noise / terrain

def ridge(x0, x1, base_y, amp, seed, rough=0.55, n=129):
    rng = np.random.default_rng(seed)
    y = np.zeros(n)
    y[0], y[-1] = rng.normal(), rng.normal()
    size, sc = n - 1, 1.0
    while size > 1:
        half = size // 2
        for i in range(half, n - 1, size):
            y[i] = (y[i - half] + y[i + half]) / 2 + rng.normal(0, sc)
        sc *= rough
        size = half
    y = (y - y.min()) / (np.ptp(y) + 1e-6)
    xs = np.linspace(x0, x1, n)
    return [(float(xs[i]), float(base_y - y[i] * amp)) for i in range(n)]


def hill(c, x0, x1, base_y, amp, seed, color, bottom=H + M, rough=0.55, top_color=None):
    pts = ridge(x0, x1, base_y, amp, seed, rough)
    path = poly(pts + [(x1, bottom), (x0, bottom)])
    top = min(p[1] for p in pts)
    if top_color:
        c.drawPath(path, lin((0, top), (0, base_y + 120), [top_color, color]))
    else:
        c.drawPath(path, paint(color))
    return pts


def fbm(h, w, octaves, base, seed, pers=0.55):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot, cell = 1.0, 0.0, base
    for _ in range(octaves):
        gh, gw = max(2, int(h / cell) + 3), max(2, int(w / cell) + 3)
        g = rng.random((gh, gw)).astype(np.float32)
        up = cv2.resize(g, (int(gw * cell), int(gh * cell)), interpolation=cv2.INTER_CUBIC)
        out += amp * up[:h, :w]
        tot += amp
        amp *= pers
        cell /= 2
    return out / tot


def clouds_image(w, h, seed, color, alpha, thresh=(0.45, 0.75), lit=None, lit_dir=(0.0, -1.0)):
    """Soft cloud layer as RGBA numpy (premultiplied)."""
    n = fbm(h // 3, w // 3, 6, 40, seed)
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
    a = np.clip((n - thresh[0]) / (thresh[1] - thresh[0]), 0, 1)
    a = a * a * (3 - 2 * a) * alpha
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    a = a * np.clip(v / 0.2, 0, 1) * np.clip((1 - v) / 0.35, 0, 1)
    rgb = np.ones((h, w, 3), np.float32) * np.array(color, np.float32)
    if lit is not None:
        # brighter edges toward the light: derivative of density
        g = np.roll(n, -6, axis=0) - n
        k = np.clip(-g * 8 + 0.3, 0, 1)[..., None]
        rgb = rgb * (1 - k) + np.array(lit, np.float32) * k
    out = np.dstack([rgb * a[..., None], a * 255]).astype(np.uint8)
    return out


# ---------------------------------------------------------------- nature

def poplar(c, x, base, h, color):
    w = h * 0.16
    c.drawPath(smooth([(x, base - h), (x + w * 0.6, base - h * 0.7), (x + w * 0.5, base - h * 0.25), (x, base - h * 0.08),
                       (x - w * 0.5, base - h * 0.25), (x - w * 0.6, base - h * 0.7)]), paint(color))
    c.drawRect(skia.Rect.MakeLTRB(x - h * 0.012, base - h * 0.12, x + h * 0.012, base), paint(color))


def oak(c, x, base, h, color, seed=0, lit=None):
    rng = np.random.default_rng(seed)
    tw = h * 0.07
    c.drawPath(poly([(x - tw, base), (x - tw * 0.6, base - h * 0.45), (x + tw * 0.6, base - h * 0.45), (x + tw, base)]), paint(color))
    blobs = []
    for i in range(14):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.05, 0.3) * h
        bx = x + math.cos(a) * r * 1.2
        by = base - h * 0.66 + math.sin(a) * r * 0.7
        br = rng.uniform(0.13, 0.22) * h
        blobs.append((bx, by, br))
    path = skia.Path()
    for bx, by, br in blobs:
        path.addCircle(bx, by, br)
    c.drawPath(path, paint(color))
    if lit:
        c.drawPath(rim(path, lit[0], lit[1], h * 0.012), paint(lit[2], lit[3]))


def dead_tree(c, x, base, h, color, seed=0, width=1.0):
    rng = np.random.default_rng(seed)

    def branch(x0, y0, ang, L, w, depth):
        x1 = x0 + math.cos(ang) * L
        y1 = y0 + math.sin(ang) * L
        c.drawLine(x0, y0, x1, y1, paint(color, stroke=max(1.2, w)))
        if depth == 0:
            return
        for _ in range(2 if depth > 2 else rng.integers(2, 4)):
            branch(x1, y1, ang + rng.uniform(-0.65, 0.65), L * rng.uniform(0.6, 0.78), w * 0.62, depth - 1)

    branch(x, base, -math.pi / 2 + rng.uniform(-0.05, 0.05), h * 0.38, h * 0.05 * width, 6)


def grass_tufts(c, x0, x1, y, h, color, seed, n=60, t=0.0, wind=0.0):
    rng = np.random.default_rng(seed)
    p = paint(color, stroke=2.4)
    for i in range(n):
        bx = rng.uniform(x0, x1)
        by = y + rng.uniform(-6, 10)
        for k in range(5):
            bh = h * rng.uniform(0.5, 1.0)
            lean = rng.uniform(-0.4, 0.4) + wind * math.sin(t * 2 + bx * 0.02)
            path = skia.Path()
            path.moveTo(bx + k * 3, by)
            path.quadTo(bx + k * 3 + lean * bh * 0.3, by - bh * 0.6, bx + k * 3 + lean * bh, by - bh)
            c.drawPath(path, p)


def furrows(c, x0, x1, y0, y1, vp, color, n=26, width=2.0):
    """Ploughed field rows converging to vanishing point vp."""
    p = paint(color, stroke=width)
    for i in range(n + 1):
        u = i / n
        xb = lerp(x0 - 900, x1 + 900, u)
        # line from bottom toward vp, clipped at y0
        tt = (y1 - y0) / (y1 - vp[1])
        xt = lerp(xb, vp[0], tt)
        c.drawLine(xb, y1, xt, y0, p)


# ---------------------------------------------------------------- buildings

def cottage(c, x, base, w, h, wall, roof, window=None, snow=False, door=True, chimney=True, dark=False):
    """Thatched cottage. window: None | (r,g,b) glow colour."""
    wl, wr = x - w / 2, x + w / 2
    wall_top = base - h * 0.55
    c.drawRect(skia.Rect.MakeLTRB(wl, wall_top, wr, base), paint(wall))
    # half-timbering
    if not dark:
        tp = paint(mix(wall, (0, 0, 0), 0.45), stroke=max(2, w * 0.018))
        c.drawLine(wl + w * 0.3, wall_top, wl + w * 0.3, base, tp)
        c.drawLine(wl + w * 0.7, wall_top, wl + w * 0.7, base, tp)
        c.drawLine(wl, wall_top + h * 0.22, wr, wall_top + h * 0.22, tp)
    # roof (thick thatch, rounded ridge)
    ov = w * 0.08
    roof_path = smooth([(wl - ov, wall_top + h * 0.04, 's'), (x - w * 0.18, base - h), (x + w * 0.18, base - h), (wr + ov, wall_top + h * 0.04, 's')])
    c.drawPath(roof_path, paint(roof))
    if not dark:
        tpp = paint(mix(roof, (0, 0, 0), 0.25), stroke=max(1.5, w * 0.008))
        for i in range(9):
            u = (i + 1) / 10
            c.drawLine(lerp(wl - ov, wr + ov, u), wall_top + h * 0.02, lerp(x - w * 0.14, x + w * 0.14, u), base - h * 0.95, tpp)
    if snow:
        c.drawPath(smooth([(wl - ov - 4, wall_top + h * 0.02, 's'), (x - w * 0.2, base - h - 8), (x + w * 0.2, base - h - 8),
                           (wr + ov + 4, wall_top + h * 0.02, 's'), (wr + ov - w * 0.1, wall_top - h * 0.06), (x, base - h * 0.78),
                           (wl - ov + w * 0.1, wall_top - h * 0.06)]), paint((228, 236, 246)))
    if chimney:
        c.drawRect(skia.Rect.MakeLTRB(x + w * 0.2, base - h * 1.05, x + w * 0.29, base - h * 0.75), paint(mix(wall, (0, 0, 0), 0.3)))
    if door:
        c.drawRect(skia.Rect.MakeLTRB(x - w * 0.09, base - h * 0.34, x + w * 0.09, base), paint(mix(wall, (0, 0, 0), 0.65)))
    wx, wy = x + w * 0.32, base - h * 0.32
    ww, wh = w * 0.13, h * 0.13
    if window:
        c.drawRect(skia.Rect.MakeXYWH(wx - ww / 2, wy - wh / 2, ww, wh), paint(window))
        c.drawCircle(wx, wy, w * 0.35, rad((wx, wy), w * 0.35, [(*window, 90), (*window, 0)], blend=skia.BlendMode.kPlus))
    else:
        c.drawRect(skia.Rect.MakeXYWH(wx - ww / 2, wy - wh / 2, ww, wh), paint(mix(wall, (0, 0, 0), 0.7)))
    return (x + w * 0.245, base - h * 1.05)   # chimney top (for smoke)


def palace(c, x0, x1, base, h, stone, roof, window_lit, lit_amt=1.0, n_bays=None, statues=True):
    """Versailles-like garden facade: rusticated ground floor, tall arched windows, balustrade with trophies."""
    width = x1 - x0
    n = n_bays or int(width / 46)
    bay = width / n
    top = base - h
    c.drawRect(skia.Rect.MakeLTRB(x0, top, x1, base), paint(stone))
    shade = mix(stone, (0, 0, 0), 0.35)
    # central projecting pavilion with columns
    cx = (x0 + x1) / 2
    pw = bay * 7
    c.drawRect(skia.Rect.MakeLTRB(cx - pw / 2, top - h * 0.04, cx + pw / 2, base), paint(mix(stone, (255, 255, 255), 0.06)))
    # string course
    c.drawRect(skia.Rect.MakeLTRB(x0, base - h * 0.42, x1, base - h * 0.4), paint(shade))
    c.drawRect(skia.Rect.MakeLTRB(x0 - 4, top - 4, x1 + 4, top + h * 0.035), paint(mix(stone, (255, 255, 255), 0.1)))
    for i in range(n):
        bx = x0 + bay * (i + 0.5)
        # ground floor arched window
        gw, gh = bay * 0.52, h * 0.3
        gtop = base - h * 0.06 - gh
        win = mix(window_lit, shade, 1 - lit_amt)
        c.drawPath(smooth([(bx - gw / 2, base - h * 0.06, 's'), (bx - gw / 2, gtop + gw / 2, 's'), (bx, gtop), (bx + gw / 2, gtop + gw / 2, 's'),
                           (bx + gw / 2, base - h * 0.06, 's')]), paint(win))
        # main floor tall arched window
        mw, mh = bay * 0.5, h * 0.36
        mtop = base - h * 0.43 - mh - h * 0.02
        c.drawPath(smooth([(bx - mw / 2, mtop + mh, 's'), (bx - mw / 2, mtop + mw / 2, 's'), (bx, mtop), (bx + mw / 2, mtop + mw / 2, 's'),
                           (bx + mw / 2, mtop + mh, 's')]), paint(win))
        c.drawLine(bx, mtop + mw * 0.3, bx, mtop + mh, paint(shade, stroke=1.5))
        # pilasters
        c.drawRect(skia.Rect.MakeLTRB(x0 + bay * i - 2, top + h * 0.04, x0 + bay * i + 3, base - h * 0.42), paint(mix(stone, (255, 255, 255), 0.08)))
    # balustrade + trophies/statues
    c.drawRect(skia.Rect.MakeLTRB(x0, top - h * 0.09, x1, top - h * 0.075), paint(stone))
    for i in range(int(width / 9)):
        xx = x0 + i * 9
        c.drawRect(skia.Rect.MakeLTRB(xx, top - h * 0.075, xx + 4, top), paint(stone))
    if statues:
        for i in range(0, n + 1, 2):
            sx = x0 + bay * i
            c.drawPath(smooth([(sx - 6, top - h * 0.09), (sx - 7, top - h * 0.16), (sx, top - h * 0.2), (sx + 7, top - h * 0.16), (sx + 6, top - h * 0.09)]), paint(stone))
    # glow of the lit windows on the gravel in front
    if lit_amt > 0:
        c.drawRect(skia.Rect.MakeLTRB(x0, base, x1, base + h * 0.25), lin((0, base), (0, base + h * 0.25), [(*window_lit, int(60 * lit_amt)), (*window_lit, 0)]))


def church(c, x, base, s, color, lit=None):
    """Small church with a steeple."""
    c.drawRect(skia.Rect.MakeLTRB(x - s * 0.5, base - s * 0.45, x + s * 0.35, base), paint(color))
    c.drawPath(poly([(x - s * 0.56, base - s * 0.45), (x - s * 0.08, base - s * 0.72), (x + s * 0.4, base - s * 0.45)]), paint(color))
    c.drawRect(skia.Rect.MakeLTRB(x + s * 0.25, base - s * 0.9, x + s * 0.5, base), paint(color))
    c.drawPath(poly([(x + s * 0.22, base - s * 0.9), (x + s * 0.375, base - s * 1.45), (x + s * 0.53, base - s * 0.9)]), paint(color))
    c.drawLine(x + s * 0.375, base - s * 1.45, x + s * 0.375, base - s * 1.6, paint(color, stroke=3))
    c.drawLine(x + s * 0.33, base - s * 1.55, x + s * 0.42, base - s * 1.55, paint(color, stroke=3))
    if lit:
        c.drawRect(skia.Rect.MakeXYWH(x - s * 0.2, base - s * 0.33, s * 0.06, s * 0.14), paint(lit))


# ---------------------------------------------------------------- people

def figure(kind='peasant', walk=0.0, facing=1, extra=None, bow=0.0, pose='stand', wig=True):
    """Silhouette in unit coordinates: feet at y=0, head top near y=-1. Returns a skia.Path."""
    parts = []
    sw = math.sin(walk) * 0.11       # leg swing
    # legs
    hip = (0.0, -0.47)
    if pose == 'sit':
        for dz in (0.0, -0.03):
            parts.append(poly([(-0.06 + dz, -0.52), (0.3 + dz, -0.5), (0.3 + dz, -0.42), (-0.06 + dz, -0.42)]))
            parts.append(poly([(0.24 + dz, -0.46), (0.31 + dz, -0.46), (0.31 + dz, -0.03), (0.38 + dz, 0.0), (0.24 + dz, 0.0)]))
    else:
        for s in (sw, -sw):
            foot = (hip[0] + s, 0.0)
            parts.append(poly([(hip[0] - 0.05, hip[1]), (hip[0] + 0.05, hip[1]), (foot[0] + 0.035, -0.03), (foot[0] + 0.075, 0.0),
                               (foot[0] - 0.045, 0.0), (foot[0] - 0.03, -0.03)]))
    nlegs = len(parts)
    if kind in ('woman', 'refugee_w'):
        parts.append(smooth([(-0.09, -0.78), (0.09, -0.78), (0.17, -0.25), (0.2, -0.02, 's'), (-0.2, -0.02, 's'), (-0.17, -0.25)]))
    elif kind == 'noble':
        parts.append(smooth([(-0.1, -0.8), (0.1, -0.8), (0.15, -0.56), (0.23, -0.27, 's'), (-0.23, -0.27, 's'), (-0.15, -0.56)]))
    elif kind == 'king':
        # long coat with skirts, cloak
        parts.append(smooth([(-0.1, -0.8), (0.1, -0.8), (0.16, -0.5), (0.19, -0.32, 's'), (-0.19, -0.32, 's'), (-0.16, -0.5)]))
        parts.append(smooth([(-0.08, -0.8), (-0.28, -0.6), (-0.34, -0.05, 's'), (-0.1, -0.05, 's'), (-0.12, -0.5)]))
    else:
        # coat / jacket to mid-thigh
        parts.append(smooth([(-0.1, -0.8), (0.1, -0.8), (0.14, -0.55), (0.15, -0.36, 's'), (-0.15, -0.36, 's'), (-0.14, -0.55)]))
    # shoulders + neck + head
    parts.append(smooth([(-0.15, -0.76), (-0.12, -0.82), (0.12, -0.82), (0.15, -0.76), (0.0, -0.7)]))
    parts.append(poly([(-0.025, -0.84), (0.025, -0.84), (0.025, -0.78), (-0.025, -0.78)]))
    parts.append(smooth([(0.0, -0.955), (0.055, -0.92), (0.06, -0.86), (0.0, -0.835), (-0.055, -0.86), (-0.06, -0.92)]))
    # arms
    def arm(sh, el, hand, w=0.045):
        a = skia.Path()
        for p0, p1 in ((sh, el), (el, hand)):
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L * w, dx / L * w
            a = skia.Op(a, poly([(p0[0] + nx, p0[1] + ny), (p1[0] + nx, p1[1] + ny), (p1[0] - nx, p1[1] - ny), (p0[0] - nx, p0[1] - ny)]), skia.PathOp.kUnion_PathOp)
            j = skia.Path()
            j.addCircle(p1[0], p1[1], w)
            a = skia.Op(a, j, skia.PathOp.kUnion_PathOp)
        return a

    arm_sw = math.sin(walk) * 0.08
    if kind == 'peasant':        # hoe over shoulder
        parts.append(arm((0.1, -0.78), (0.16, -0.62), (0.22, -0.72)))
        parts.append(arm((-0.1, -0.78), (-0.12, -0.6), (-0.1 - arm_sw, -0.46)))
        parts.append(poly([(0.3, -0.98), (0.33, -0.98), (-0.05, -0.38), (-0.08, -0.38)]))
        parts.append(poly([(0.27, -1.0), (0.36, -0.95), (0.345, -0.925), (0.26, -0.97)]))
        parts.append(smooth([(-0.105, -0.925), (-0.055, -0.995), (0.055, -0.995), (0.105, -0.925), (0.0, -0.905)]))      # felt hat
    elif kind == 'soldier':      # tricorne + musket on shoulder
        parts.append(arm((0.1, -0.78), (0.15, -0.64), (0.06, -0.72)))
        parts.append(arm((-0.1, -0.78), (-0.12 - arm_sw, -0.6), (-0.1 - arm_sw * 1.5, -0.46)))
        parts.append(poly([(0.05, -0.68), (0.09, -0.7), (-0.12, -1.25), (-0.14, -1.24)]))
        parts.append(poly([(-0.13, -1.24), (-0.12, -1.25), (-0.15, -1.36), (-0.16, -1.35)]))
        parts.append(poly([(-0.11, -0.93), (0.0, -1.0), (0.11, -0.93), (0.07, -0.96), (0.0, -0.98), (-0.07, -0.96)]))
        parts.append(smooth([(-0.11, -0.92), (-0.08, -0.99), (0.08, -0.99), (0.11, -0.92), (0.0, -0.94)]))
    elif kind == 'noble':        # periwig, smallsword at the hip, hat under the arm
        if wig:
            parts.append(smooth([(-0.085, -0.94), (-0.05, -0.995), (0.05, -0.995), (0.085, -0.94), (0.095, -0.84), (0.07, -0.73), (-0.07, -0.73), (-0.095, -0.84)]))
        parts.append(poly([(-0.02, -0.5), (0.0, -0.53), (-0.46, -0.2), (-0.48, -0.17)]))
        parts.append(poly([(0.02, -0.56), (0.06, -0.55), (0.0, -0.47), (-0.04, -0.48)]))
        parts.append(arm((0.1, -0.78), (0.15, -0.62), (0.05, -0.53)))
        parts.append(arm((-0.1, -0.78), (-0.13, -0.6), (-0.1 - arm_sw, -0.47)))
    elif kind == 'king':         # full-bottomed wig, cane
        parts.append(smooth([(-0.09, -0.94), (-0.05, -1.0), (0.05, -1.0), (0.09, -0.94), (0.1, -0.84), (0.08, -0.74), (-0.08, -0.74), (-0.1, -0.84)]))
        parts.append(arm((0.1, -0.78), (0.16, -0.6), (0.24, -0.5)))
        parts.append(poly([(0.235, -0.52), (0.255, -0.52), (0.29, 0.0), (0.27, 0.0)]))
        parts.append(arm((-0.1, -0.78), (-0.17, -0.62), (-0.12, -0.52)))
    elif kind in ('refugee', 'refugee_w'):   # bundle on back, stick
        parts.append(smooth([(-0.1, -0.82), (-0.3, -0.78), (-0.33, -0.55), (-0.1, -0.52)]))
        parts.append(arm((0.1, -0.78), (0.17, -0.62), (0.22, -0.55)))
        parts.append(poly([(0.21, -0.75), (0.235, -0.75), (0.3, 0.0), (0.275, 0.0)]))
        if kind == 'refugee_w':
            parts.append(smooth([(-0.07, -0.93), (0.0, -0.99), (0.07, -0.93), (0.08, -0.8), (-0.08, -0.8)]))
    elif kind == 'woman':
        parts.append(arm((0.1, -0.78), (0.13, -0.6), (0.06, -0.52)))
        parts.append(arm((-0.1, -0.78), (-0.13, -0.6), (-0.06, -0.52)))
        parts.append(smooth([(-0.07, -0.93), (0.0, -0.99), (0.07, -0.93), (0.08, -0.8), (-0.08, -0.8)]))
    elif kind == 'cheer':        # arm raised
        parts.append(arm((0.1, -0.78), (0.18, -0.95), (0.2, -1.12)))
        parts.append(arm((-0.1, -0.78), (-0.12, -0.6), (-0.1, -0.46)))
        parts.append(smooth([(-0.12, -0.93), (-0.06, -0.99), (0.06, -0.99), (0.12, -0.93), (0.0, -0.91)]))
    elif kind == 'torch':        # torch-bearer
        parts.append(arm((0.1, -0.78), (0.17, -0.85), (0.2, -1.0)))
        parts.append(poly([(0.19, -0.95), (0.215, -0.95), (0.21, -1.2), (0.195, -1.2)]))
        parts.append(arm((-0.1, -0.78), (-0.12, -0.6), (-0.1, -0.46)))
    elif kind == 'huddled':      # crouched by the fire
        parts = [smooth([(-0.3, 0.0, 's'), (-0.32, -0.25), (-0.2, -0.5), (0.0, -0.58), (0.14, -0.52), (0.22, -0.3), (0.3, 0.0, 's')]),
                 smooth([(-0.02, -0.66), (0.06, -0.62), (0.08, -0.54), (0.0, -0.5), (-0.08, -0.54)])]
    elif kind == 'kneel':
        parts = [smooth([(-0.25, 0.0, 's'), (-0.22, -0.2), (-0.1, -0.35), (-0.02, -0.68), (0.1, -0.68), (0.14, -0.4), (0.3, -0.18), (0.32, 0.0, 's')]),
                 smooth([(0.04, -0.8), (0.1, -0.76), (0.1, -0.7), (0.04, -0.67), (-0.02, -0.7)])]
    else:
        parts.append(arm((0.1, -0.78), (0.13, -0.6), (0.1 + arm_sw, -0.46)))
        parts.append(arm((-0.1, -0.78), (-0.12, -0.6), (-0.1 - arm_sw, -0.46)))
    if bow:
        upper = union(parts[nlegs:])
        m = skia.Matrix()
        m.setRotate(bow, 0.0, -0.47)
        upper.transform(m)
        path = union(parts[:nlegs] + [upper])
    else:
        path = union(parts)
    if facing < 0:
        path = transformed(path, 1, 1, 0, 0, flip=True)
    return path


def draw_figure(c, kind, x, base, h, color, walk=0.0, facing=1, rimlight=None, bow=0.0, pose='stand', wig=True):
    p = transformed(figure(kind, walk, facing, bow=bow, pose=pose, wig=wig), h, h, x, base)
    c.drawPath(p, paint(color))
    if rimlight:
        lx, ly, rc, ra, w = rimlight
        c.drawPath(rim(p, lx, ly, w), paint(rc, ra))
    return p


def horse(c, x, base, h, color, phase=0.0, facing=1):
    """Simple horse silhouette (height h at withers ~0.62h)."""
    s = h
    f = facing
    def P(px, py):
        return (x + px * s * f, base + py * s)
    body = smooth([P(-0.42, -0.62), P(-0.1, -0.68), P(0.3, -0.64), P(0.42, -0.6), P(0.44, -0.44), P(0.3, -0.36), P(-0.3, -0.36), P(-0.46, -0.46)])
    neck = smooth([P(0.28, -0.64), P(0.42, -0.9), P(0.5, -1.0), P(0.66, -0.88), P(0.64, -0.82), P(0.52, -0.84), P(0.44, -0.6)])
    tail = smooth([P(-0.44, -0.62), P(-0.58, -0.5), P(-0.6, -0.2), P(-0.54, -0.22), P(-0.48, -0.5)])
    legs = []
    for i, lx in enumerate((-0.34, -0.22, 0.24, 0.36)):
        sw = math.sin(phase + i * 1.7) * 0.06
        legs.append(poly([P(lx - 0.035, -0.4), P(lx + 0.035, -0.4), P(lx + 0.025 + sw, 0.0), P(lx - 0.025 + sw, 0.0)]))
    path = union([body, neck, tail] + legs)
    c.drawPath(path, paint(color))
    return path


# ---------------------------------------------------------------- light

def god_rays(c, x, y, n, length, color, alpha, t=0.0, spread=math.pi * 2, start=0.0):
    p = skia.Paint(AntiAlias=True)
    p.setBlendMode(skia.BlendMode.kPlus)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
    rng = np.random.default_rng(3)
    for i in range(n):
        a = start + spread * i / n + 0.03 * math.sin(t * 0.4 + i)
        wdt = rng.uniform(0.02, 0.06)
        al = alpha * rng.uniform(0.4, 1.0) * (0.75 + 0.25 * math.sin(t * 0.9 + i * 2.1))
        p.setShader(skia.GradientShader.MakeRadial((x, y), length, [col(*color, int(al * 255)), col(*color, 0)]))
        c.drawPath(poly([(x, y), (x + math.cos(a - wdt) * length, y + math.sin(a - wdt) * length),
                         (x + math.cos(a + wdt) * length, y + math.sin(a + wdt) * length)]), p)


def glow(c, x, y, r, color, alpha):
    c.drawCircle(x, y, r, rad((x, y), r, [(*color, int(alpha * 255)), (*color, int(alpha * 60)), (*color, 0)], [0, 0.35, 1], blend=skia.BlendMode.kPlus))


def flame(c, x, y, s, t, seed=0):
    k = 1 + 0.15 * math.sin(t * 17 + seed) + 0.1 * math.sin(t * 29 + seed * 2)
    sway = 0.15 * math.sin(t * 9 + seed)
    c.drawPath(smooth([(x + sway * s, y - s * 1.6 * k), (x + s * 0.45, y - s * 0.5), (x + s * 0.3, y), (x - s * 0.3, y), (x - s * 0.45, y - s * 0.5)]),
               paint((255, 170, 60), blend=skia.BlendMode.kPlus))
    c.drawPath(smooth([(x + sway * s * 0.6, y - s * 0.95 * k), (x + s * 0.22, y - s * 0.3), (x + s * 0.12, y), (x - s * 0.12, y), (x - s * 0.22, y - s * 0.3)]),
               paint((255, 240, 190)))
