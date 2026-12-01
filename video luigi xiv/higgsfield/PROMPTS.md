# Prompt per Higgsfield: POV Luigi XIV

Ci sono 11 clip da generare in Higgsfield, con queste impostazioni comuni:
- formato **9:16 verticale**;
- modello Cinema Studio (oppure il modello video che usi di solito);
- **senza testo e senza audio**: voce, sottotitoli e musica li aggiunge il montaggio automatico.

Salva ogni clip con il nome indicato nella cartella `video luigi xiv/higgsfield/clips/`, poi
lancia:

```bash
cd "video luigi xiv/sorgente"
python3 assemble.py ../luigi_xiv_higgsfield.mp4
```

La durata minima indicata è quella del tratto di voce che la clip deve coprire. Se la clip è più
corta, il montaggio la rallenta un po' per farla bastare; se è più lunga, la taglia.

Movimenti di camera: nell'app scegli il preset col nome indicato. Tra parentesi c'è il valore
`camera_movement` dell'API Cinema Studio, quando esiste.

Stile da aggiungere in fondo a **ogni** prompt:

> photorealistic, cinematic, shot on 35mm film, shallow depth of field, natural film grain,
> historically accurate 17th-century France, volumetric light, no text, no watermark

---

### 01_king.mp4: almeno 9 s · camera **Crane Up** (dolly-in, se il crane non c'è)
> Low-angle shot rising up the golden gates of the Palace of Versailles at sunrise, 1661. The
> camera cranes up past gilded wrought-iron bars with a radiant sun emblem to reveal young King
> Louis XIV in a full curly black periwig, embroidered coat and red-heeled shoes, standing on a
> balcony with a cane, silhouetted against a huge rising sun, god rays, golden haze.

### 02_village.mp4: almeno 8 s · camera **FPV Drone** (pov)
> FPV drone dive from a pink dawn sky down over a poor French village in 1661: thatched-roof stone
> cottages with chimney smoke, muddy road, morning mist, ploughed brown fields. The drone swoops
> low over the furrows toward a tired peasant in a felt hat and patched coat carrying a wooden
> hoe on his shoulder.

### 03_taxes.mp4: almeno 8 s · camera **Dolly In** (dolly-in)
> Slow push-in on a rough wooden table inside a dark peasant cottage, 17th-century France: stacks
> of worn silver and copper coins, an open tax ledger with quill and inkwell, a small bowl of
> coarse salt, a candle flickering. In the bright open doorway behind, the silhouette of a tax
> collector in a tricorn hat and long coat waits. Warm candlelight, dust in the air.

### 04_versailles.mp4: almeno 7 s · camera **Truck Right** (oppure Arc / drone-orbit)
> Sideways tracking shot along the garden facade of the Palace of Versailles in 1682: endless
> rows of tall arched windows, gilded rooftop statues, formal parterre gardens with
> embroidered box hedges, gravel paths, fountains spraying water. Courtiers in silk gowns and
> periwigs stroll past. Cone-shaped topiaries pass in the blurred foreground. Bright afternoon,
> blue sky, opulent.

### 05_bread.mp4: almeno 5 s · camera **Crash Zoom In** (crush-zoom)
> Crash zoom onto a rustic wooden table in a dim cottage, 17th-century France: a hard loaf of
> dark rye bread, a few crumbs and an old knife next to a wooden bowl of thin vegetable soup
> with steam rising. Grey daylight from a small window, poverty, a stub of candle.

### 06_war.mp4: almeno 10 s · camera **Handheld** (handheld)
> Handheld shot in a French village street in 1688, overcast sky: a column of French infantry in
> tricorn hats and grey-white coats, muskets on their shoulders, marches through the mud behind a
> drummer and a white royal flag. Dust and smoke. In the foreground, a peasant mother in a
> headscarf watches anxiously, out of focus.

### 07_exile.mp4: almeno 10 s · camera **Dolly Out** (dolly-out)
> Moonlit night in 1685, France: a small group of Huguenot refugees (men, women and a child)
> walk away along a pale country road toward the horizon, carrying bundles on their backs and
> pulling a small handcart, one holding a lantern. A village church with a steeple stands on a
> hill. Cold blue moonlight, stars, sorrowful mood. The camera pulls back slowly.

### 08_famine.mp4: almeno 8 s · camera **Dolly In** (dolly-in)
> Bleak overcast landscape in 1693 France during the great famine: ruined, flattened wheat fields
> under cold drizzle, a dead leafless tree with crows taking off, empty thatched cottages, a few
> simple wooden crosses in the distance. A gaunt peasant kneels in the mud of his failed field.
> Desaturated grey-brown colours, wind.

### 09_winter.mp4: almeno 7 s · camera **Handheld** (handheld)
> The Great Frost of 1709 in a French village at dusk: heavy snowfall, frozen trees, thatched
> cottages buried in snow with icicles, one window glowing. In the foreground, wooden wine
> barrels covered in frost and icicles. A shivering peasant wrapped in a blanket crouches beside
> a small fire. Cold blue light against the warm firelight.

### 10_funeral.mp4: almeno 10 s · camera **Crane Down**
> Night, September 1715: the funeral cortege of King Louis XIV moves along a road toward the
> Basilica of Saint-Denis. A black hearse with black ostrich plumes is drawn by black horses,
> escorted by torch-bearers. The camera cranes down from the night sky to a crowd of commoners
> watching from the roadside, some indifferent, some raising their arms and celebrating. Warm
> torchlight, smoke.

### 11_outro.mp4: almeno 5 s · camera **Crash Zoom Out** (dolly-out, molto veloce)
> Golden-hour sunset over a wheat field in France, around 1715: starts as an extreme close-up of
> a weathered peasant's face under a felt hat, then zooms out quickly to reveal him standing alone
> in the swaying wheat, a hoe on his shoulder, looking at the distant Palace of Versailles glowing
> on the horizon. Lens flare, epic and melancholic.
