# The Huguenots and the Edict of Fontainebleau: strategic map

Horizontal video, 1920×1080 at 30 fps, about 2 minutes 17 seconds, with an English voice-over. It
uses the same map format as the Bastille video, on a map of Europe built from real
longitude/latitude points.

## Story beats and facts

1. **18 October 1685.** Louis XIV signs the Edict of Fontainebleau. Close to a million French
   Protestants are affected (estimates range from about 700,000 to 1,000,000; the counter shows
   ~800,000).
2. **1598.** The Edict of Nantes, signed by Henri IV, protected their temples, their schools and
   their fortified towns (*places de sûreté*).
3. **Where they lived:** a crescent across the south and west of France: La Rochelle and Poitou,
   the Cévennes and Languedoc, the Dauphiné, Montauban, Béarn, Normandy.
4. **"Un roi, une loi, une foi"** (one king, one law, one faith).
5. **1681.** The dragonnades in Poitou: dragoons billeted in Protestant homes until the family
   converted.
6. The mass "conversions" let the king believe the edict was no longer needed.
7. **What the edict ordered:**
   - temples to be demolished;
   - pastors to leave the kingdom within 15 days;
   - children to be baptized Catholic;
   - ordinary Protestants forbidden to emigrate, with the galleys as the penalty for men.
8. **The Refuge.** About 200,000 fled anyway: roughly 50,000 to the Dutch Republic, 50,000 to
   England, about 20,000 to Switzerland and about 20,000 to Brandenburg. These figures are
   approximate.
9. **29 October 1685.** The Edict of Potsdam, issued by Frederick William, Elector of Brandenburg,
   invited the Huguenots in.
10. **By 1700,** about one in five people in Berlin was French.
11. **The galleys.** Around 1,500 men were condemned to the galleys.
12. **1702.** The Camisard revolt in the Cévennes.
13. **1787.** The Edict of Tolerance restored the Protestants' civil rights, 102 years later.
14. **The word.** The English word *refugee*, from the French *réfugié*, came into use in the
    1680s for the Huguenots.

## Rebuilding it (`sorgente/`)

```bash
KOKORO_MODELS=/path/to/models python3 tts.py     # voice (Kokoro, am_michael) -> audio/ + timings.json
python3 huguenots.py times                       # when each event happens
python3 huguenots.py preview 30,60,90            # PNG stills in preview/
python3 huguenots.py render ../huguenots_fontainebleau.mp4 --jobs 4
```
