# POV: sei un cittadino qualunque nella Francia di Luigi XIV

## Versione Higgsfield (fotorealistica)

1. Apri `higgsfield/PROMPTS.md`: per ognuna delle 11 riprese ci sono il prompt e il movimento di
   camera da usare in Higgsfield.
2. Salva le clip generate in `higgsfield/clips/` (`01_king.mp4` ... `11_outro.mp4`).
3. Lancia `cd sorgente && python3 assemble.py ../luigi_xiv_higgsfield.mp4`.

Il montaggio fa tutto da solo:
- adatta ogni clip a 9:16 e alla durata della sua ripresa;
- aggiunge voce, musica, effetti, sottotitoli parola per parola e l'anno in alto.

## Versione illustrata (già pronta: `luigi_xiv_pov.mp4`)

Short verticale 1080×1920 a 30 fps, circa 85 secondi. Il formato è quello dei POV storici in stile
Higgsfield:
- una ripresa diversa ogni 4-9 secondi, ciascuna con il suo movimento di camera;
- sottotitoli grandi parola per parola, con la parola detta evidenziata in giallo;
- l'anno in alto e la voce narrante in seconda persona;
- musica con colpi e whoosh nei tagli.

La grafica è illustrata e generata da codice: silhouette, luce, nebbia, particelle e profondità di
campo. Non è il fotorealismo di Higgsfield.

## Le 11 riprese

| # | Ripresa | Camera | Contenuto |
|---|---|---|---|
| 1 | king | crane up | 1661, il Re Sole sul balcone col sole dietro |
| 2 | village | FPV dive | il villaggio all'alba, il contadino (8 francesi su 10) |
| 3 | taxes | push in | taglia, decima, gabella; il riscossore sulla porta |
| 4 | versailles | truck laterale | 1682, la corte a Versailles: giardini e fontane |
| 5 | bread | crash zoom | pane nero e zuppa |
| 6 | war | camera a mano | 1688, la milizia estratta a sorte |
| 7 | exile | pull back | 1685, revoca dell'Editto di Nantes |
| 8 | famine | dolly in | 1693, la grande carestia |
| 9 | winter | camera a mano lenta | 1709, il Grande Inverno |
| 10 | funeral | crane down | 1715, il corteo funebre del re |
| 11 | outro | crash zoom out | "Saresti sopravvissuto davvero?" |

## Come si modifica

Tutto è in `sorgente/`:

- **Testi** in `script.json`:
  - `text` è il testo letto dalla voce: gli anni vanno scritti in lettere, così la voce li pronuncia
    bene;
  - `display` decide come appaiono nei sottotitoli (per esempio "milleseicentosessantuno" → "1661");
  - `camera` sceglie il movimento di camera.
- **Voce**: `KOKORO_MODELS=/cartella/modelli python3 tts.py` rigenera `audio/*.wav` e
  `timings.json`. Usa Kokoro, voce `im_nicola`. Le durate delle riprese seguono la voce.
- **Anteprima**: `python3 render.py preview king:2.0,war:3.5` salva dei PNG in `preview/`.
- **Video completo**: `python3 render.py render ../luigi_xiv_pov.mp4 --jobs 4`.
- **Scene**: le illustrazioni sono in `scenes.py`, una funzione per scena con livelli a profondità
  diverse per la parallasse. Gli strumenti di disegno (casolari, Versailles, figure, alberi, luci)
  sono in `kit.py`.
- **Camera, sottotitoli, color grading e audio** sono in `render.py`:
  - la camera è in `camera()`;
  - la musica è un clavicembalo in Re minore con pad di archi, generata da codice;
  - gli effetti sono boom, whoosh, rullo di tamburo, uccelli, fuoco, campane, monete;
  - la musica si abbassa da sola sotto la voce.

Servono Python 3 con `numpy`, `scipy`, `opencv-python`, `skia-python`, `soundfile`, `kokoro-onnx`,
più `ffmpeg` e il font Inter.
