# La presa della Bastiglia: mappa tattica animata

Video orizzontale 1920×1080 a 30 fps, circa 2 minuti, con voce narrante in italiano. Il formato è
quello delle mappe di battaglia virali, come "Battaglia di Puebla".

**Interfaccia:**
- data e ora che avanzano nel riquadro in alto;
- mini-mappa della Francia;
- contatori di assalitori, difensori e caduti;
- schede ritratto in stile incisione;
- etichette sulla mappa e sottotitoli.

**Mappe:** tre mappe generate da codice:
- la Francia;
- Parigi nel 1789, con Senna, Invalides, Hôtel de Ville, Bastiglia e muro dei Fermiers généraux;
- la pianta tattica della Bastiglia: 8 torri, fossato, cortili, ponti levatoi, rue Saint-Antoine.

**Cosa succede sulla mappa:**
- i reparti si muovono: folla, invalidi, granatieri svizzeri e Guardie Francesi con i cannoni;
- spari e fumo, sincronizzati con l'audio;
- il primo ponte crolla e il ponte principale si abbassa;
- compaiono la bandiera bianca e i 7 prigionieri;
- alla fine, il diario di Luigi XVI: "Rien."

## Fatti usati

- 14 luglio 1789: la mattina la folla prende circa 30.000 fucili agli Invalides, ma senza polvere.
  I 250 barili di polvere erano stati portati alla Bastiglia pochi giorni prima.
- Difensori: 114 (82 invalidi e 32 granatieri svizzeri), con circa 15 cannoni. Governatore:
  Bernard-René de Launay.
- Dalle 10 trattative con i delegati dell'Hôtel de Ville.
- Verso le 13:30 vengono tagliate le catene del primo ponte levatoio e si apre il fuoco.
- Verso le 15:30 arrivano le Guardie Francesi di Pierre-Augustin Hulin, con i cannoni.
- Alle 17 de Launay minaccia di far saltare la polvere, poi si arrende.
- Dentro c'erano solo 7 prigionieri.
- Circa 100 morti tra gli assalitori (98) e 1 solo tra i difensori durante l'assedio. De Launay fu
  ucciso dopo la resa.
- Nel diario di Luigi XVI, alla data del 14 luglio, c'è scritto solo "Rien".

## Rifarlo (`sorgente/`)

```bash
KOKORO_MODELS=/cartella/modelli python3 tts.py     # voce (Kokoro, im_nicola) -> audio/ + timings.json
python3 bastille.py times                          # i tempi di ogni evento
python3 bastille.py preview 30,60,90               # PNG in preview/
python3 bastille.py render ../presa_della_bastiglia.mp4 --jobs 4
```

- I testi sono in `script.json`: `display` trasforma le parole lette in cifre per i sottotitoli.
- Gli eventi sono agganciati alle parole della voce, nel dizionario `K` di `bastille.py`.
- La camera, i reparti, le etichette, le schede e l'audio sono tutti in `bastille.py`.
- Gli strumenti di disegno sono in `kit.py`.
