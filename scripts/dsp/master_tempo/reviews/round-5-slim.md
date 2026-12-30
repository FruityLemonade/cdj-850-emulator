# Independent blind review, round 5: slim against full (2026-12-30)

Four tracks. A new reviewer who saw only letters. Key, added afterwards: **A = stock, B = planned splicing (`cand1`),
C = slim (`main_cpu/planned.c`).** The text below is the reviewer's own, unchanged.

---

**Short version:** A is clearly and consistently worst. I can't separate B and C on quality. All three work by cutting and joining pieces of the original. The differences lie in where they join and how they treat drum hits.

**1. Ranking**
- **Tempo:** B = C, then A. Confidence that A is last is very high. There is no preference between B and C.
- **Key shift:** the same, with the same confidence.
- **A vs B and A vs C: systematic.** A has the larger spectral error in all 16 track/mode cases and in 97–99% of 2-second blocks. It also loses more level at joins in bass, mids and highs in nearly every case.
- **B vs C: chance only, for quality.** Average spectral error differs by 0.006 dB (tempo) and 0.003 dB (key), with a block-to-block spread of 0.04 dB. The sign is close to a coin toss. The one consistent difference is that C makes 2–3% fewer, slightly longer joins. I found no measurable benefit from that.

**2. Per version** (times are positions in the named file)

| All 16 files | A | B | C |
|---|---|---|---|
| Spectral error, tempo / key (dB) | 0.35 / 0.39 | 0.20 / 0.25 | 0.19 / 0.25 |
| Bass dips >2 dB | 204 | 14 | 13 |
| Mid dips >2 dB | 255 | 0 | 0 |
| High dips >2 dB | 227 | 66 | 63 |
| Hits weakened >2 dB, of ~2,200 | 90 | 0 | 0 |
| Time bass is >2 ms off the mids, tempo / key | 6.5 / 7.5% | 0.8 / 1.4% | 0.7 / 1.3% |
| Bass level vs original (dB) | about -0.2 | 0.0 | 0.0 |

**A**
- **Strengths:** no clicks, and held notes only modestly rougher than B/C on average.
- **Doubled drum hits when stretching** (tempo-8%, key_up2): a copy lands roughly 10–18 ms before the real hit, sometimes at nearly full level. My detector flags about 7% of hits at tempo-8% and 10% at key_up2, leaving out Stardust, where the detector is unreliable. Examples I confirmed in the level curves:
  - Equazion 4 tempo-8% 29.05 s
  - Energize tempo-8% 27.01 s
  - Energize key_up2 22.15 s
- **Swallowed attacks when shortening** (tempo+6%, key_down2): about 11% of key_down2 hits lose more than 2 dB. Worst:
  - Stardust key_down2 21.51 s (-8.4 dB)
  - Energize key_down2 38.35 s (-7.8 dB)
  - Energize key_down2 36.24 s (-7.5 dB)
- **Holes:**
  - Bass: Rainbow key_up2 38.21 s (5.5 dB), Stardust key_up2 19.24 s (5.0 dB)
  - Mids: Rainbow key_up2 15.98 s (5.6 dB)
  - Highs: Stardust tempo+6% 18.64 s and 27.97 s (9 dB)
- **Held notes and vocals:** 3 to 6% of held moments on Rainbow key shifts are more than 3 dB rougher than the original, against 0–2% for B/C.

**B**
- **Strengths:** between joins it matches the original essentially exactly, the bass is steady, and no hit is weakened by more than 0.9 dB.
- **Faults:** short dips in the highs, the largest on Stardust: tempo-8% 17.89 s (5.5 dB), key_up2 16.47 s (4.3 dB). Worst bass dip is 2.8 dB (Stardust tempo-8% 4.48 s). Held notes on Stardust key_down2 are slightly rough, with 3.5% of held moments more than 3 dB rougher.

**C**
- **Strengths:** the same as B.
- **Faults:** the same kind and amount as B. Highs dip 4.0 dB at Stardust tempo+6% 26.64 s, and bass dips 2.8 dB at Energize key_up2 3.69 s. There is one weak early copy of a hit at Equazion 4 tempo-8% 26.72 s. One case is not evidence of a trend.

**All three:** timing wanders by about 4 ms (standard deviation), slightly worse for A on key shift (4.6 vs 3.9–4.0). I found no join clicks in any version.

**3. Fault types unique to one version**
- Yes, for A: regular doubled hits, clearly weakened attacks, bass joined separately from the mids so the two drift apart, and a small steady level loss.
- B and C have no fault type that the other lacks.

**4. Limits**
- I can't listen, so audibility is my judgement. A's doubled and weakened hits should be audible. B versus C very probably isn't.
- There are only four tracks, about 40 s each, so results may not carry over to other music.
- Level comparisons allow a few ms of time shift (±18 ms for the dip counts). That hides very short faults, for all versions alike.
- Double-hit detection is unreliable on Stardust, whose own sound repeats closely.
- For key shift I undid the pitch change first. The remaining error includes my own resampling, equally for all versions.
- My roughness measure is crude. I didn't isolate the vocal break, so I can't give a separate vocal verdict.
- I didn't test stereo image beyond overall width, or shifts beyond 2 semitones.

**5. Good enough for ±2 semitones?**
- **A:** no, not for clean club use. Drums flam going up and lose punch going down.
- **B:** yes, by measurement. Expect slight roughness on sustained sounds going down.
- **C:** yes, the same as B.

**6. Quick listening tests**
1. Energize key_up2, 22.15 s, A vs B or C: doubled hit in A.
2. Energize key_down2, 38.35 s, A vs B: weakened hit in A.
3. Equazion 4 tempo-8%, 29.05 s, A vs B or C: doubled hit in A.

No B vs C moment is worth a test: any single spot would only show where the joins happened to fall.
