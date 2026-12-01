#!/usr/bin/env python3
"""Renderer: camera presets, captions, grading, audio mix.

  python3 render.py preview king:2.0,war:3.5      # PNG stills in ./preview (shot:second)
  python3 render.py render ../luigi_xiv_pov.mp4 [--jobs 4]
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

import scenes as S
from kit import W, H, M, col, paint, lin

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
LEAD = 0.2          # silence before the voice in each shot
TAIL = 0.3          # after the voice
CFG = json.load(open(os.path.join(HERE, 'script.json'), encoding='utf-8'))
TIM = json.load(open(os.path.join(HERE, 'timings.json'), encoding='utf-8'))
SHOTS = []
_t = 0.0
for sh in CFG['shots']:
    d = round(max(4.0, LEAD + TIM[sh['id']]['duration'] + TAIL) * FPS) / FPS
    SHOTS.append(dict(sh, start=_t, dur=d))
    _t += d
TOTAL = _t
NFRAMES = int(round(TOTAL * FPS))
YEARS = {s['id']: s['year'] for s in CFG['shots'] if s.get('year')}
WHIP_IN = {s['id'] for s in CFG['shots'] if s.get('whip')}
FIRST = CFG['shots'][0]['id']

FONT_BLACK = skia.Typeface.MakeFromFile('/usr/share/fonts/opentype/inter/Inter-Black.otf')
FONT_BOLD = skia.Typeface.MakeFromFile('/usr/share/fonts/opentype/inter/Inter-Bold.otf')


# ---------------------------------------------------------------- easing / noise

def ease_io(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def ease_out(u, p=3):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** p


def ease_in(u, p=2):
    u = min(max(u, 0.0), 1.0)
    return u ** p


def shake(t, seed, amp):
    return amp * (math.sin(t * 7.3 + seed) * 0.5 + math.sin(t * 13.1 + seed * 2) * 0.3 + math.sin(t * 2.3 + seed * 3) * 0.6)


# ---------------------------------------------------------------- camera presets

def camera(name, t, T):
    u = t / T
    c = dict(x=0.0, y=0.0, zoom=1.06, dolly=0.0, rot=0.0)
    if name == 'craneUp':
        c.update(y=420 - 480 * ease_io(u), zoom=1.08, dolly=0.04 + 0.12 * u)
    elif name == 'fpvDive':
        k = ease_io(min(1, t / 3.2))
        c.update(y=-520 + 640 * k, dolly=0.62 * k + 0.05 * u, zoom=1.05, rot=2.5 * math.sin(t * 1.1) * (1 - k * 0.6), x=-60 * k)
    elif name == 'pushIn':
        c.update(dolly=0.38 * ease_io(u), zoom=1.05, x=40 * u, y=120 * ease_io(u))
    elif name == 'truck':
        c.update(x=-290 + 580 * ease_io(u), zoom=1.12, dolly=0.08)
    elif name == 'crashZoom':
        k = ease_out((t - 0.45) / 0.22, 4) if t > 0.45 else 0.0
        z = 1.04 + 0.56 * k + 0.05 * u
        c.update(zoom=z, x=-110 * k, y=330 * k)
        if 0.45 < t < 1.0:
            c['x'] += shake(t, 1, 10 * (1 - (t - 0.45) / 0.55))
            c['y'] += shake(t, 2, 8 * (1 - (t - 0.45) / 0.55))
    elif name == 'handheld':
        c.update(x=shake(t, 1, 14), y=shake(t, 2, 10), rot=shake(t, 3, 0.7), zoom=1.1, dolly=0.12 * u)
    elif name == 'pullBack':
        c.update(dolly=0.55 * (1 - ease_out(u, 2)), zoom=1.06, y=180 * (1 - ease_out(u, 2)))
    elif name == 'dollyIn':
        c.update(dolly=0.42 * ease_io(u), zoom=1.05, x=-50 + 100 * u, y=60 * u)
    elif name == 'handheldSlow':
        c.update(x=shake(t * 0.6, 4, 9), y=shake(t * 0.6, 5, 7), rot=shake(t * 0.6, 6, 0.5), zoom=1.08, dolly=0.25 * ease_io(u))
    elif name == 'craneDown':
        c.update(y=-460 + 520 * ease_io(u), zoom=1.08, dolly=0.08)
    elif name == 'float':
        c.update(x=shake(t * 0.5, 8, 6), y=shake(t * 0.5, 9, 5), rot=shake(t * 0.5, 10, 0.4), zoom=1.05)
    elif name == 'fpvForward':
        c.update(dolly=0.95 * ease_io(u) + 0.1 * u, zoom=1.05, rot=1.6 * math.sin(t * 0.9), y=-30 * u, x=shake(t, 7, 6))
    elif name == 'crashZoomOut':
        k = ease_out(t / 0.7, 4)
        c.update(zoom=2.5 - 1.42 * k, x=-205 * (1 - k), y=30 * (1 - k), dolly=0.05 * u)
    return c


def whip_offset(shot_id, t):
    if shot_id in WHIP_IN and t < 0.22:
        k = 1 - t / 0.22
        return 950 * k ** 2.2
    return 0.0


# ---------------------------------------------------------------- captions

def chunks_for(shot_id):
    words = TIM[shot_id]['words']
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) == 3 or w['w'][-1] in '.,?!:' or (len(cur) == 2 and len(''.join(x['w'] for x in cur)) > 16):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def disp(word):
    core = word.strip('.,;:')
    key = core.lower().rstrip('?!')
    mapped = CFG['display'].get(key)
    if mapped:
        return mapped + (core[-1] if core[-1] in '?!' else '')
    return core.upper()


CHUNKS = {sh['id']: chunks_for(sh['id']) for sh in SHOTS}


def draw_text_line(c, items, cx, y, size, active_idx, pop):
    """items: list of display words. Draw centred with outline; the active word is yellow."""
    font = skia.Font(FONT_BLACK, size)
    space = font.measureText(' ')
    widths = [font.measureText(w) for w in items]
    total = sum(widths) + space * (len(items) - 1)
    if total > 980:
        return draw_text_line(c, items, cx, y, size * 980 / total, active_idx, pop)
    c.save()
    c.translate(cx, y)
    c.scale(pop, pop)
    x = -total / 2
    shadow = paint((0, 0, 0), 150, blur=10)
    stroke = skia.Paint(AntiAlias=True, Color=col(0, 0, 0), Style=skia.Paint.kStroke_Style, StrokeWidth=size * 0.16, StrokeJoin=skia.Paint.kRound_Join)
    for i, (w, wd) in enumerate(zip(items, widths)):
        blob = skia.TextBlob.MakeFromString(w, font)
        c.drawTextBlob(blob, x + 4, 8, shadow)
        c.drawTextBlob(blob, x, 0, stroke)
        fill = paint((255, 214, 10) if i == active_idx else (255, 255, 255))
        c.drawTextBlob(blob, x, 0, fill)
        x += wd + space
    c.restore()


def draw_captions(c, shot, t):
    tv = t - LEAD
    chs = CHUNKS[shot['id']]
    for i, ch in enumerate(chs):
        s = ch[0]['s']
        e = chs[i + 1][0]['s'] if i + 1 < len(chs) else ch[-1]['e'] + 0.35
        if s - 0.04 <= tv < e:
            active = max([j for j, w in enumerate(ch) if w['s'] - 0.03 <= tv] or [0])
            k = min(1.0, (tv - s + 0.04) / 0.12)
            pop = 0.84 + 0.16 * (1 + 2.2 * (k - 1) ** 3 + 1.2 * (k - 1) ** 2) if k < 1 else 1.0
            draw_text_line(c, [disp(w['w']) for w in ch], W / 2, 1340, 92, active, pop)
            break


def draw_tag(c, shot, t):
    if shot['id'] == FIRST and t < 3.6:
        a = min(1, t / 0.4) * min(1, (3.6 - t) / 0.4)
        c.saveLayerAlpha(None, int(255 * a))
        lines = CFG['title'].split('\n')
        font = skia.Font(FONT_BLACK, 62)
        for i, line in enumerate(lines):
            wdt = font.measureText(line)
            blob = skia.TextBlob.MakeFromString(line, font)
            y = 300 + i * 78
            st = skia.Paint(AntiAlias=True, Color=col(0, 0, 0), Style=skia.Paint.kStroke_Style, StrokeWidth=11, StrokeJoin=skia.Paint.kRound_Join)
            c.drawTextBlob(blob, W / 2 - wdt / 2, y, st)
            c.drawTextBlob(blob, W / 2 - wdt / 2, y, paint((255, 255, 255)))
        c.restore()
        return
    year = YEARS.get(shot['id'])
    if not year:
        return
    t0 = 3.6 if shot['id'] == FIRST else 0.25
    if t < t0:
        return
    a = min(1, (t - t0) / 0.5) * min(1, (shot['dur'] - t) / 0.3)
    font = skia.Font(FONT_BOLD, 40)
    txt = '  '.join(year)
    wdt = font.measureText(txt)
    c.saveLayerAlpha(None, int(230 * a))
    c.drawTextBlob(skia.TextBlob.MakeFromString(txt, font), W / 2 - wdt / 2, 250, paint((255, 255, 255)))
    lp = paint((255, 255, 255), 180, stroke=2)
    c.drawLine(W / 2 - wdt / 2 - 120, 236, W / 2 - wdt / 2 - 30, 236, lp)
    c.drawLine(W / 2 + wdt / 2 + 30, 236, W / 2 + wdt / 2 + 120, 236, lp)
    c.restore()


# ---------------------------------------------------------------- post

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGN = (1 - 0.5 * np.clip(((XX - W / 2) / (W * 0.7)) ** 2 + ((YY - H / 2) / (H * 0.62)) ** 2, 0, 1.5) ** 1.3)[..., None]
_rng = np.random.default_rng(5)
GRAIN = [cv2.resize(_rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (W, H)) for _ in range(6)]


def grade(img, g):
    lum = img @ np.array([0.299, 0.587, 0.114], np.float32)
    img = lum[..., None] + (img - lum[..., None]) * g.get('sat', 1.0)
    w = g.get('warm', 0.0)
    img = img * np.array([1 + w * 0.5, 1 + w * 0.12, 1 - w * 0.5], np.float32)
    # teal shadows / warm highlights (cinematic split tone)
    sh = np.clip(1 - lum * 2, 0, 1)[..., None]
    img = img + sh * np.array([-0.012, 0.006, 0.02], np.float32)
    ctr = g.get('contrast', 1.0)
    img = (img - 0.5) * ctr + 0.5
    return img


def motion_blur(img, dx, dy, zr):
    if abs(zr - 1) > 0.012:
        acc = img.copy()
        n = 6
        for i in range(1, n):
            s = 1 + (zr - 1) * i / n * 0.9
            m = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s)
            acc += cv2.warpAffine(img, m, (W, H), borderMode=cv2.BORDER_REFLECT)
        img = acc / n
    L = int(min(120, math.hypot(dx, dy)))
    if L >= 6:
        k = np.zeros((L, L), np.float32)
        ang = math.atan2(dy, dx)
        cv2.line(k, (int(L / 2 - math.cos(ang) * L / 2), int(L / 2 - math.sin(ang) * L / 2)),
                 (int(L / 2 + math.cos(ang) * L / 2), int(L / 2 + math.sin(ang) * L / 2)), 1.0, 1)
        k /= k.sum()
        img = cv2.filter2D(img, -1, k, borderType=cv2.BORDER_REFLECT)
    return img


def post(img, f, g):
    img = grade(img, g)
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    bright = np.clip(small - 0.62, 0, None)
    bloom = cv2.GaussianBlur(bright, (0, 0), 6) * 0.9 + cv2.GaussianBlur(bright, (0, 0), 22) * 1.2
    img = img + cv2.resize(bloom, (W, H)) * 0.8
    img = img * VIGN
    img = img + GRAIN[f % len(GRAIN)][..., None] * 0.022
    return np.clip(img, 0, 1)


# ---------------------------------------------------------------- frame rendering

class Renderer:
    def __init__(self):
        self.cache = {}

    def scene(self, sid):
        if sid not in self.cache:
            self.cache.clear()
            self.cache[sid] = S.BUILDERS[sid]()
        return self.cache[sid]

    def draw_world(self, c, sc, t, cam):
        for L in sc.layers:
            p = 0.15 + 0.85 * L.d
            s = cam['zoom'] * (1 + cam['dolly'] * L.d)
            c.save()
            c.translate(W / 2, H / 2)
            c.rotate(cam['rot'])
            c.scale(s, s)
            c.translate(-W / 2 - cam['x'] * p, -H / 2 - cam['y'] * p)
            if L.img is not None:
                c.drawImage(L.img, -M, -M, skia.SamplingOptions(skia.FilterMode.kLinear))
            if L.dyn is not None:
                L.dyn(c, t)
            c.restore()
        if sc.screen:
            sc.screen(c, t)

    def frame(self, f):
        T = f / FPS
        shot = next(s for s in SHOTS if s['start'] <= T + 1e-6 < s['start'] + s['dur']) if T < TOTAL else SHOTS[-1]
        t = T - shot['start']
        sc = self.scene(shot['id'])
        cam = camera(shot['camera'], t, shot['dur'])
        cam['x'] += whip_offset(shot['id'], t)
        prev = camera(shot['camera'], max(0, t - 1 / FPS), shot['dur'])
        prev['x'] += whip_offset(shot['id'], max(0, t - 1 / FPS))
        surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
        c = surf.getCanvas()
        c.clear(col(0, 0, 0))
        self.draw_world(c, sc, t, cam)
        img = surf.toarray()[..., :3].astype(np.float32) / 255
        dx = -(cam['x'] - prev['x']) * cam['zoom'] * 0.75
        dy = -(cam['y'] - prev['y']) * cam['zoom'] * 0.75
        zr = (cam['zoom'] * (1 + cam['dolly'] * 0.6)) / (prev['zoom'] * (1 + prev['dolly'] * 0.6))
        img = motion_blur(img, dx, dy, zr)
        img = post(img, f, sc.grade)
        # fade from black at the very start, to black at the end
        if T < 0.3:
            img *= T / 0.3
        if T > TOTAL - 0.6:
            img *= max(0, (TOTAL - T) / 0.6)
        # overlay text (not graded)
        out = (img * 255).astype(np.uint8)
        rgba = np.dstack([out, np.full((H, W, 1), 255, np.uint8)])
        surf2 = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
        c2 = surf2.getCanvas()
        c2.drawImage(skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType), 0, 0)
        if T < TOTAL - 0.4:
            draw_tag(c2, shot, t)
            draw_captions(c2, shot, t)
        return surf2.toarray()[..., :3]


# ---------------------------------------------------------------- audio

SR = 48000


def make_audio(path):
    from scipy.signal import butter, sosfilt, resample_poly
    rng = np.random.default_rng(1661)
    n = int((TOTAL + 0.5) * SR)
    music = np.zeros((n, 2))
    sfx = np.zeros((n, 2))
    voice = np.zeros(n)

    def F(x, kind, f, order=2):
        return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x)

    def add(buf, sig, at, g=1.0, pan=0.5):
        i = int(at * SR)
        if i >= n:
            return
        sig = sig[:n - i]
        if buf.ndim == 1:
            buf[i:i + len(sig)] += sig * g
        else:
            buf[i:i + len(sig), 0] += sig * g * math.sqrt(1 - pan)
            buf[i:i + len(sig), 1] += sig * g * math.sqrt(pan)

    # voice
    import soundfile as sf
    for sh in SHOTS:
        y, sr = sf.read(os.path.join(HERE, 'audio', sh['id'] + '.wav'))
        y = resample_poly(y, SR, sr)
        add(voice, y, sh['start'] + LEAD, 1.0)

    # ---- music: harpsichord (Karplus-Strong) arpeggios over a string pad, D minor
    def pluck(freq, dur=1.4, bright=0.55):
        N = int(SR / freq)
        buf = rng.uniform(-1, 1, N)
        out = np.zeros(int(dur * SR))
        for i in range(len(out)):
            out[i] = buf[i % N]
            buf[i % N] = bright * buf[i % N] + (1 - bright) * buf[(i + 1) % N] if i % N else 0.996 * 0.5 * (buf[0] + buf[N - 1])
        return out * np.exp(-np.arange(len(out)) / SR / 0.9)

    def ks(freq, dur=1.3):
        # vectorised Karplus-Strong with a simple lowpass loop
        N = int(round(SR / freq))
        L = int(dur * SR)
        out = np.zeros(L + N)
        out[:N] = rng.uniform(-1, 1, N)
        for start in range(N, L + N, N):
            seg = out[start - N:start]
            nxt = 0.497 * (seg + np.roll(seg, -1))
            end = min(start + N, L + N)
            out[start:end] = nxt[:end - start]
        out = out[:L]
        return F(out, 'highpass', 120) * np.exp(-np.arange(L) / SR / 1.1)

    def note(m):
        return 440 * 2 ** ((m - 69) / 12)

    prog = [[50, 53, 57, 62], [46, 50, 53, 58], [53, 57, 60, 65], [48, 52, 55, 60]]   # Dm Bb F C
    bpm = 92
    beat = 60 / bpm
    pattern = [0, 1, 2, 3, 2, 1, 2, 3]
    tt = 0.0
    bar = 0
    pad = np.zeros(n)
    while tt < TOTAL:
        chord = prog[bar % 4]
        for k, idx in enumerate(pattern):
            at = tt + k * beat / 2
            if at >= TOTAL:
                break
            m = chord[idx] + 12
            add(music, ks(note(m), 1.3), at, 0.16 * (1.15 if k == 0 else 1.0), pan=0.35 + 0.3 * (idx / 3))
        # bass + pad
        L = int(4 * beat * SR)
        ts = np.arange(L) / SR
        e = np.minimum(1, ts / 0.6) * np.minimum(1, (4 * beat - ts) / 0.6)
        for m in chord[:3]:
            for det in (-0.08, 0.08):
                ph = 2 * np.pi * note(m) * (1 + det / 100) * ts
                pad_sig = (2 * (ph / (2 * np.pi) % 1) - 1)
                i0 = int(tt * SR)
                seg = pad[i0:i0 + L]
                seg += (pad_sig * e)[:len(seg)] * 0.05
        add(music, np.sin(2 * np.pi * note(chord[0] - 12) * ts) * e * 0.18, tt, 1.0)
        tt += 4 * beat
        bar += 1
    pad = F(pad, 'lowpass', 1400)
    music[:, 0] += pad
    music[:, 1] += pad

    # ---- sound design
    def boom(dur=3.0):
        L = int(dur * SR)
        ts = np.arange(L) / SR
        b = np.sin(2 * np.pi * (48 * ts - 6 * ts * ts)) * np.exp(-ts / 0.9)
        b += F(rng.normal(0, 1, L), 'lowpass', 300) * np.exp(-ts / 0.4) * 0.6
        return b

    def whoosh(dur=0.45, up=True):
        L = int(dur * SR)
        ts = np.arange(L) / SR
        x = F(rng.normal(0, 1, L), 'bandpass', [400, 6000])
        env = np.sin(np.pi * ts / dur) ** 2
        return x * env

    def noise_bed(dur, lo, hi, g):
        L = int(dur * SR)
        x = F(rng.normal(0, 1, L), 'bandpass', [lo, hi])
        e = np.minimum(1, np.arange(L) / SR / 0.6) * np.minimum(1, (dur - np.arange(L) / SR) / 0.6)
        return x * e * g

    def chirp_birds(dur, count):
        L = int(dur * SR)
        out = np.zeros(L)
        for _ in range(count):
            at = int(rng.uniform(0, dur - 0.3) * SR)
            ln = int(rng.uniform(0.05, 0.14) * SR)
            ts = np.arange(ln) / SR
            f0 = rng.uniform(2800, 4500)
            s = np.sin(2 * np.pi * (f0 * ts + rng.uniform(-8000, 8000) * ts * ts)) * np.sin(np.pi * ts / ts[-1])
            out[at:at + ln] += s * rng.uniform(0.05, 0.12)
        return out

    def crackle(dur, rate):
        L = int(dur * SR)
        out = F(rng.normal(0, 1, L), 'lowpass', 900) * 0.15
        for _ in range(int(dur * rate)):
            at = int(rng.uniform(0, dur - 0.02) * SR)
            ln = int(0.006 * SR)
            out[at:at + ln] += rng.normal(0, 1, ln) * np.exp(-np.arange(ln) / ln * 4) * rng.uniform(0.3, 0.9)
        return F(out, 'highpass', 200)

    def tone(freqs, dur, decay):
        L = int(dur * SR)
        ts = np.arange(L) / SR
        return sum(a * np.sin(2 * np.pi * f * ts) for f, a in freqs) * np.exp(-ts / decay)

    for sh in SHOTS:
        st, du, sid = sh['start'], sh['dur'], sh['id']
        tags = set(sh.get('sfx', []))
        if sid in WHIP_IN:
            add(sfx, whoosh(0.4), st - 0.12, 0.5, 0.6)
        if 'boom' in tags:
            add(sfx, boom(), st, 0.5)
        if sh['camera'] == 'crashZoom':
            add(sfx, whoosh(0.3), st + 0.38, 0.6)
            add(sfx, boom(1.2), st + 0.66, 0.35)
        if sh['camera'] == 'crashZoomOut':
            add(sfx, whoosh(0.6), st, 0.55)
        if 'birds' in tags:
            add(sfx, chirp_birds(du, 16), st, 0.6, 0.4)
        if 'water' in tags:
            add(sfx, noise_bed(du, 800, 8000, 0.06), st, 1, 0.55)
        if 'murmur' in tags:
            add(sfx, noise_bed(du, 180, 1100, 0.07), st)
            for k in range(int(du * 3)):
                add(sfx, noise_bed(0.35, rng.uniform(300, 600), rng.uniform(1200, 2400), 0.05), st + rng.uniform(0, du - 0.4), 1, rng.uniform(0.2, 0.8))
        if 'crackle' in tags:
            add(sfx, crackle(du, 16), st, 0.3, 0.55)
        if 'rustle' in tags:
            for k in range(4):
                add(sfx, noise_bed(0.6, 2000, 9000, 0.05), st + 0.6 + k * 1.4, 1, 0.4 + 0.1 * k)
        if 'steps' in tags:
            for k in range(int(du / 0.45)):
                add(sfx, F(rng.normal(0, 1, int(0.08 * SR)), 'bandpass', [150, 2500]) * np.exp(-np.arange(int(0.08 * SR)) / SR / 0.015), st + k * 0.45, 0.18, 0.45 + 0.1 * (k % 2))
        if 'shimmer' in tags:
            for k in range(10):
                add(sfx, tone([(rng.uniform(2500, 5000), 1.0)], 1.2, 0.4), st + 0.3 + k * 0.45, 0.025, rng.uniform(0.2, 0.8))
        if 'cutlery' in tags:
            for k in range(7):
                add(sfx, tone([(rng.uniform(3000, 5500), 1.0), (rng.uniform(6000, 8000), 0.4)], 0.2, 0.04), st + 0.5 + k * 0.5 + rng.uniform(0, 0.2), 0.07, rng.uniform(0.3, 0.7))
        if 'horn' in tags:
            add(sfx, tone([(233, 1.0), (466, 0.5), (699, 0.3), (932, 0.15)], 1.6, 0.9) * np.minimum(1, np.arange(int(1.6 * SR)) / SR / 0.08), st + 1.2, 0.05, 0.7)
        if 'coins' in tags:
            for k in range(8):
                add(sfx, tone([(4200, 1.0), (6100, 0.6)], 0.25, 0.05), st + 0.9 + k * 0.28 + rng.uniform(0, 0.08), 0.07, rng.uniform(0.3, 0.7))
        if 'blade' in tags:
            L = int(1.4 * SR)
            ts = np.arange(L) / SR
            ring = (np.sin(2 * np.pi * 1850 * ts) + 0.5 * np.sin(2 * np.pi * 3720 * ts)) * np.exp(-ts / 0.5)
            scrape = F(rng.normal(0, 1, L), 'bandpass', [3000, 9000]) * np.exp(-((ts - 0.15) / 0.12) ** 2)
            add(sfx, ring * 0.5 + scrape, st + 0.5, 0.12)
        if 'clock' in tags:
            for k in range(int(du)):
                add(sfx, tone([(2600, 1.0)], 0.04, 0.005) + F(rng.normal(0, 1, int(0.04 * SR)), 'highpass', 2000) * 0.3, st + 0.5 + k, 0.12)

    # mix: duck music under the voice
    env = np.abs(voice)
    env = F(env, 'lowpass', 6, 1)
    duck = 1 - 0.55 * np.clip(env / (env.max() * 0.18 + 1e-9), 0, 1)
    music *= duck[:, None]
    # fades
    fade = np.ones(n)
    fi = int(0.4 * SR)
    fade[:fi] = np.linspace(0, 1, fi)
    fo = int(1.6 * SR)
    end = int(TOTAL * SR)
    fade[end - fo:end] = np.linspace(1, 0, fo)
    fade[end:] = 0
    mix = (music * 0.9 + sfx * 0.9) * fade[:, None]
    v = voice / (np.sqrt(np.mean(voice[voice != 0] ** 2)) + 1e-9) * 0.16
    mix[:, 0] += v
    mix[:, 1] += v
    mix = 0.95 * np.tanh(mix / 0.95)
    data = (mix[:end] * 32767).astype(np.int16)
    with wave.open(path, 'wb') as wv:
        wv.setnchannels(2)
        wv.setsampwidth(2)
        wv.setframerate(SR)
        wv.writeframes(data.tobytes())


# ---------------------------------------------------------------- main

def render_range(args):
    a, b, path = args
    r = Renderer()
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
    for f in range(a, b):
        ff.stdin.write(np.ascontiguousarray(r.frame(f)).tobytes())
        if f % 100 == 0:
            print('frame', f, flush=True)
    ff.stdin.close()
    ff.wait()
    return path


def main():
    mode = sys.argv[1]
    if mode == 'preview':
        os.makedirs(os.path.join(HERE, 'preview'), exist_ok=True)
        r = Renderer()
        for item in sys.argv[2].split(','):
            sid, sec = item.split(':')
            sh = next(s for s in SHOTS if s['id'] == sid)
            f = int((sh['start'] + float(sec)) * FPS)
            cv2.imwrite(os.path.join(HERE, 'preview', f'{sid}_{sec}.png'), cv2.cvtColor(r.frame(f), cv2.COLOR_RGB2BGR))
            print('ok', sid, sec, flush=True)
    elif mode == 'audio':
        make_audio(os.path.join(HERE, 'mix.wav'))
        print('audio ok', TOTAL)
    elif mode == 'render':
        out = os.path.abspath(sys.argv[2])
        jobs = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 4
        tmp = os.path.join(HERE, '_parts')
        os.makedirs(tmp, exist_ok=True)
        # split on shot boundaries so each worker builds few scenes
        bounds = [int(round(s['start'] * FPS)) for s in SHOTS] + [NFRAMES]
        target = NFRAMES / jobs
        cuts, acc = [0], 0
        for b in bounds[1:-1]:
            if b - cuts[-1] >= target * 0.9 and len(cuts) < jobs:
                cuts.append(b)
        cuts.append(NFRAMES)
        ranges = [(cuts[i], cuts[i + 1], os.path.join(tmp, f'p{i}.mp4')) for i in range(len(cuts) - 1)]
        from multiprocessing import Pool
        with Pool(len(ranges)) as pool:
            parts = pool.map(render_range, ranges)
        with open(os.path.join(tmp, 'list.txt'), 'w') as fh:
            fh.writelines(f"file '{p}'\n" for p in parts)
        wav = os.path.join(tmp, 'mix.wav')
        make_audio(wav)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(tmp, 'list.txt'), '-i', wav,
                        '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-b:v', '7000k', '-maxrate', '10000k', '-bufsize', '16000k',
                        '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
        print('done', out, f'{TOTAL:.1f}s')


if __name__ == '__main__':
    main()
