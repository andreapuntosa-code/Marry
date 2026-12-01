# POV: you're a nobleman at the Sun King's court

Vertical short, 1080×1920 at 30 fps, about 68 seconds, in English. It is made in the style of
Higgsfield's historical POVs: one shot every 4-9 seconds with its own camera move, big
word-by-word captions with the spoken word in yellow, the year or time at the top, a voice-over in
the second person, baroque music, and whooshes and booms on the cuts.

The film follows one day of a *noblesse d'épée* nobleman at Versailles in 1685:
- waking up in a tiny attic room;
- the valet dressing him;
- the crowded corridors;
- the king's lever at 8:30;
- the Hall of Mirrors;
- the king's dinner at 1 PM;
- the gardens and the royal hunt;
- card games and debts;
- a sword now used only for bowing;
- back to his room at midnight.

The corridor and the Hall of Mirrors are drawn in real 3D perspective, frame by frame, so the
camera flies forward like an FPV drone.

## How to change it (`sorgente/`)

- **`script.json`**, one entry per shot:
  - `text` is the narration;
  - `camera` is the camera preset;
  - `year` is the label shown at the top;
  - `whip` marks a whip-pan cut;
  - `sfx` lists the sound tags.
  - `display` turns spoken words into caption text, for example "sixteen-eighty-five" → "1685".
- **Voice:** run `KOKORO_MODELS=/path/to/models python3 tts.py`. It uses Kokoro with the
  `am_michael` voice.
- **Previews:** `python3 render.py preview wake:2.0,mirrors:3.0`.
- **Full video:** `python3 render.py render ../nobleman_versailles_pov.mp4 --jobs 4`.
- **Where things are drawn:**
  - the scenes are in `scenes.py`; the `Gallery` class there is the fly-through perspective engine;
  - figures, buildings and light are in `kit.py`;
  - camera, captions, grading and the audio mix (harpsichord, pad and sound design) are in
    `render.py`.
