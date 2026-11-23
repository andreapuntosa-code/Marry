#!/usr/bin/env python3
"""Voice-over with Kokoro (local, free). Writes audio/<shot>.wav and timings.json.

Word times are exact per sentence and spread proportionally to word length inside each sentence.
Usage: KOKORO_MODELS=/path/to/models python3 tts.py
"""
import json
import os
import re

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

HERE = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(HERE, 'script.json'), encoding='utf-8'))
v = cfg['voice']
models = os.environ.get('KOKORO_MODELS', os.path.join(HERE, 'models'))
k = Kokoro(os.path.join(models, 'kokoro-v1.0.onnx'), os.path.join(models, 'voices-v1.0.bin'))
SR = 24000
PAUSE = 0.22
os.makedirs(os.path.join(HERE, 'audio'), exist_ok=True)


def trim(y, thr=0.012):
    idx = np.where(np.abs(y) > thr * np.abs(y).max())[0]
    return y if len(idx) == 0 else y[max(0, idx[0] - 240): idx[-1] + 480]


out = {}
for shot in cfg['shots']:
    sentences = [s for s in re.split(r'(?<=[.?!])\s+', shot['text']) if s]
    parts, words, t = [np.zeros(int(0.05 * SR), np.float32)], [], 0.05
    for i, s in enumerate(sentences):
        y, _ = k.create(s, voice=v['voice'], speed=v['speed'], lang=v['lang'])
        y = trim(np.asarray(y, np.float32))
        dur = len(y) / SR
        toks = s.split()
        weights = np.array([len(re.sub(r'[^\w]', '', w)) + 1.5 for w in toks], float)
        # leave a little room for the punctuation pause inside the sentence
        edges = np.concatenate([[0], np.cumsum(weights)]) / weights.sum() * dur * 0.97
        for j, w in enumerate(toks):
            words.append({'w': w, 's': round(t + edges[j], 3), 'e': round(t + edges[j + 1], 3)})
        parts.append(y)
        t += dur
        gap = PAUSE if i < len(sentences) - 1 else 0.1
        parts.append(np.zeros(int(gap * SR), np.float32))
        t += gap
    audio = np.concatenate(parts)
    audio = (audio / (np.abs(audio).max() + 1e-9) * 0.9).astype(np.float32)
    sf.write(os.path.join(HERE, 'audio', shot['id'] + '.wav'), audio, SR)
    out[shot['id']] = {'duration': round(len(audio) / SR, 3), 'words': words}
    print(f"{shot['id']}: {len(audio) / SR:.2f} s")
json.dump(out, open(os.path.join(HERE, 'timings.json'), 'w'), ensure_ascii=False, indent=1)
