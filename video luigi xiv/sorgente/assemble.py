#!/usr/bin/env python3
"""Assemble the Higgsfield clips into the final POV video.

Put the clips in ../higgsfield/clips/ named as in ../higgsfield/PROMPTS.md (01_king.mp4 ... 11_outro.mp4).
Each clip is fitted to its shot (cropped to 9:16, trimmed, or slowed down if too short); then the
voice-over, music, sound effects, word-by-word captions and year tags are laid on top.

  python3 assemble.py ../luigi_xiv_higgsfield.mp4
Missing clips are replaced by a black card naming the file, so you can check the timing early.
"""
import os
import subprocess
import sys

import cv2
import numpy as np
import skia

import render as R
from kit import W, H, col, paint

HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.path.join(HERE, '..', 'higgsfield', 'clips')
TMP = os.path.join(HERE, '_assemble')
FPS = R.FPS


def probe_duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                         capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def fit_clip(src, dst, dur):
    """Crop/scale to 1080x1920, 30 fps, exactly `dur` seconds (slowed down if the clip is shorter)."""
    d = probe_duration(src)
    stretch = max(1.0, dur / d * 1.001)
    vf = (f'setpts={stretch:.5f}*PTS,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},'
          f'fps={FPS},trim=duration={dur:.3f},setsar=1')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-an', '-vf', vf, '-c:v', 'libx264', '-preset', 'fast', '-crf', '14',
                    '-pix_fmt', 'yuv420p', dst], check=True)
    return stretch


def placeholder(name):
    s = skia.Surface.MakeRaster(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
    c = s.getCanvas()
    c.clear(col(14, 14, 18))
    font = skia.Font(R.FONT_BOLD, 44)
    for i, line in enumerate(('CLIP MANCANTE', name)):
        wdt = font.measureText(line)
        c.drawTextBlob(skia.TextBlob.MakeFromString(line, font), W / 2 - wdt / 2, 760 + i * 70, paint((200, 200, 200)))
    return s.toarray()[..., :3].copy()


def main():
    out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'luigi_xiv_higgsfield.mp4'))
    os.makedirs(TMP, exist_ok=True)
    sources = []
    for i, sh in enumerate(R.SHOTS):
        name = f"{i + 1:02d}_{sh['id']}.mp4"
        src = os.path.join(CLIPS, name)
        if os.path.exists(src):
            dst = os.path.join(TMP, name)
            st = fit_clip(src, dst, sh['dur'])
            note = f' (rallentata x{st:.2f})' if st > 1.01 else ''
            print(f'ok  {name}{note}')
            sources.append(('clip', dst))
        else:
            print(f'--  {name} mancante')
            sources.append(('missing', placeholder(name)))

    wav = os.path.join(TMP, 'mix.wav')
    R.make_audio(wav)

    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-b:v', '9000k',
                           '-maxrate', '12000k', '-bufsize', '18000k', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                           '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
    alpha = np.full((H, W, 1), 255, np.uint8)
    for (kind, src), sh in zip(sources, R.SHOTS):
        cap = cv2.VideoCapture(src) if kind == 'clip' else None
        n = int(round(sh['dur'] * FPS))
        last = None
        for k in range(n):
            if cap is not None:
                ok, bgr = cap.read()
                if ok:
                    last = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                frame = last if last is not None else np.zeros((H, W, 3), np.uint8)
            else:
                frame = src
            t = k / FPS
            T = sh['start'] + t
            img = frame.astype(np.float32)
            if T < 0.3:
                img *= T / 0.3
            if T > R.TOTAL - 0.6:
                img *= max(0.0, (R.TOTAL - T) / 0.6)
            surf = skia.Surface.MakeRaster(info)
            c = surf.getCanvas()
            rgba = np.ascontiguousarray(np.dstack([img.astype(np.uint8), alpha]))
            c.drawImage(skia.Image.fromarray(rgba, colorType=skia.kRGBA_8888_ColorType), 0, 0)
            if T < R.TOTAL - 0.4:
                R.draw_tag(c, sh, t)
                R.draw_captions(c, sh, t)
            ff.stdin.write(np.ascontiguousarray(surf.toarray()[..., :3]).tobytes())
        if cap is not None:
            cap.release()
    ff.stdin.close()
    ff.wait()
    print('done', out, f'{R.TOTAL:.1f}s')


if __name__ == '__main__':
    main()
