# Independent blind review, round 4: with "Bass apart" (2026-12-30)

Four tracks. A new reviewer who saw only letters. Key, added afterwards: **A = planned splicing (`cand1`), B = "Bass apart" (cdjs-350-mod 9de82dc, their own C code), C = stock, D = option 2 (`wsola2`), E = planned splicing with spectral join (`cand2`).**
The text below is the reviewer's own, unchanged.

---

All findings come from analysis. Nobody has listened, so every audibility claim is a judgement.

## 1. Verdict

**Tempo change and key shift give the same ranking: A > D ≈ E > C ≈ B.**

- **A first:** fairly confident. It has the fewest faults on nearly every measure, but it isn't perfect.
- **D against E:** a toss-up. D loses on bass. E sometimes knocks out a whole note. I lean slightly to D.
- **C against B:** order unknown, because their faults differ.

Averages are close: overall level is within about 0.3 dB, and drums keep their level in every version. On most bars the differences are probably marginal, which fits the owner not being able to choose. The gaps come from isolated moments. The largest should be audible on headphones, and may pass unnoticed on a club system.

## 2. Each version

"Hole" means the level falls more than 3 dB below anything the original does within about ±13 ms.

**A**
- **Strengths:** almost no holes above 250 Hz on any track. No significantly weakened drum hits (0% down more than 2 dB). All bands stay together.
- **Faults:** occasional bass holes when stretching. Rainbow tempo-8% has 13 dB holes at 63 Hz, about 44 ms long, at 12.79 and 22.29 s. Hits wander by about 4 ms (standard deviation), up to 14 ms.

**D**
- **Strengths:** mids nearly as clean as A. Kick timing is steadier than A's in tempo files (3.0–3.8 ms against 4.5).
- **Faults:** uneven bass, with both holes and bumps.
  - Equazion 4 key_down2: holes 7% of the time at 50 Hz, bumps 7% at 80 Hz.
  - Rainbow tempo-8%: 15 dB hole at 8.13 s (63 Hz).
  - Stardust key_down2 at 18.8 s: the sharp front of a hit is shaved off.

**E**
- **Strengths:** bass about as steady as A's, clean highs.
- **Faults:** loses mid-range content, worst around 1 kHz (holes up to 3.5% of the time).
  - A Stardust hit at source 18.8 s is badly weakened in three of four files: −9 dB in key_down2 (18.82 s), −6 dB in tempo+6% (17.42 s), −4 dB in tempo-8% (20.43 s).
  - Rainbow has 11–12 dB holes about 56 ms long: key_down2 at 26.17 s, tempo-8% at 28.61 s.

**C**
- **Strengths:** good kick timing (about 3 ms).
- **Faults:**
  - Doubled attacks: Equazion 4 key_up2 at 31.36 s clearly shows two peaks about 10 ms apart, where the original has one.
  - Softened hats: 14% lose more than 2 dB in key_down2. Example: Stardust at 37.4 s, −4 dB.
  - Worst bass on Rainbow: holes 11% of the time and bumps 9%. Example: tempo-8% at 13.32 s, 17 dB.

**B**
- **Strengths:** steadiest mid and hat timing (about 3 ms), few doubled hits.
- **Faults:**
  - A recurring hole around 630 Hz, typical of two bands cancelling where they join. It is there 18–21% of the time on Stardust, 6–7% on Rainbow and 3–5% on the others. Holes reach 10–14 dB for about 60 ms.
  - Bass and low mids are more than 5 ms out of step with the mids or highs 34–53% of the time. The others are mostly under 20%, though C reaches 37%.
  - I expect a slightly hollow or phasey low-mid and looser kicks.
  - Hats occasionally drop about 4 dB: Stardust tempo-8% at 24.34 s.

## 3. Where results disagree

- **Slowing down and key up** (which I treated as a stretch) cause more bass holes in every version. A goes from almost none to 2–4% in the lowest bands.
- **Speeding up and key down** cause more lost or weakened hits, especially in C and E.
- **Drums:** B has the best mid/hat timing, while C and D have the best kick timing. A isn't the timing winner.
- **Vocal/pad break:** C and D look worst in the bass, B at 630 Hz, E near 1 kHz. A's advantage is clearest here.
- **Metrics conflict:** average spectral difference puts E level with A and hides E's lost notes. Raw doubled-hit and pre-echo flags blamed A, D and E, but the Energize examples I plotted were hits moved by several ms, not echoes.

## 4. Not determined, and weaknesses

- Real audibility and masking.
- Vocals and consonants weren't isolated, so I can't call voice flutter or cut consonants beyond band-level holes.
- I ran no dedicated click test.
- Energize gave no usable kick measurements. The larger kick test covered both tempo directions but was cut short for key shift, where kick evidence is thin.
- For key shift I undid the pitch change and compared with the original. The changed formants and top end were not judged.
- My low-bass measure is less certain than the mid-range one.
- Only four tracks and modest changes. There was no commercial player or varispeed version as a yardstick.
- No meaningful overall stereo change or speed drift found.

## 5. Good enough for ±2 semitones?

**A: probably, for DJ use**, with occasional bass flaws on exposed material. **D and E: usable but not clean.** **B and C: I wouldn't ship them as they stand.** None is transparent. The formant shift, common to all, may bother listeners on vocals more than the choice among A, D and E.

## 6. Three quick listening tests

1. **Stardust key_down2, 18.8 s:** E loses the hit. Compare with A.
2. **Stardust key_up2, 16.6 s:** B's low-mid hole (12 dB). Compare with A.
3. **Equazion 4 key_up2, 31.36 s:** C's doubled attack. Compare with A.

Loop about 1 second around each, on headphones. If the owner can't hear these, the choice hardly matters for sound.
