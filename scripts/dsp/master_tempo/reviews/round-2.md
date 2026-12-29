# Independent blind review, round 2 (2026-12-30)

A new reviewer who saw only letters. Key, added afterwards: **A = stock, B = planned splicing (`cand1`), C = Rubber Band (commercial-grade library via pedalboard, as a yardstick), D = option 2 (`wsola2`), E = planned splicing with spectral join (`cand2`).**
The reviewer did not know that C was the yardstick, so "no commercial player to compare with" below is only partly true.
The text below is the reviewer's own, unchanged.

---

**Independent review of A to E: measured only, nobody listened**

## 1. Verdict

| | Tempo change | Key shift |
|---|---|---|
| 1st | B | B |
| 2nd/3rd (near tie) | D, E | D, E |
| 4th | A | A |
| 5th | C | C, unless smooth sustain matters more than punch |

- **B first:** fairly confident for tempo, moderately for key. Its lead over D and E is a few isolated moments and probably marginal on a club system.
- **A below B, D and E:** moderately confident. Its damaged hits are occasional but should be audible.
- **C last:** highly confident it is the odd one out. Its softened attacks should be plainly audible. Whether you would dislike them more than the others' roughness is a listening call.

No version is transparent. As a yardstick I wrote a very basic cut-and-overlap stretcher. On average spectral error, B, D, E and A beat it only modestly (tempo 1.02–1.13 dB vs 1.33; key 1.19–1.35 vs 1.46). They are clearly better on lost hits, except A.

**Hits whose attack lost more than 3 dB (300 Hz–8 kHz):**

| | A | B | C | D | E | Basic |
|---|---|---|---|---|---|---|
| Tempo (~1,500 hits) | 36 | 1 | 729 | 4 | 16 | 68 |
| Key (~506 hits) | 25 | 1 | 243 | 2 | 9 | 33 |

**Roughness on sustained sound** (level error in dB, low/mid/high; lower is better):

| | A | B | C | D | E |
|---|---|---|---|---|---|
| Tempo | 1.26/.73/.54 | .56/.61/.47 | .73/.59/.27 | .95/.67/.55 | .61/.86/.52 |
| Key | .99/.74/.59 | .59/.63/.53 | .61/.64/.29 | 1.09/.82/.64 | .64/1.0/.61 |

## 2. Each version

Times are positions in the named file.

**B**
- Strengths: almost no lost attacks, stable bass, and the most even sustain of the punchy group.
- Faults: local timing wanders by about 1–2 ms, like A, D and E. Some roughness remains.
- Peaks rise up to 1.3 dB on Stardust key shifts.
- Listen: Equazion key_down2 at 4.58 and 5.76 s, its weakest hits (−4 to −5 dB).

**D**
- Strengths: hits nearly as intact as B's, with the smallest peak growth on Stardust key shifts (+0.6 to +0.8 dB).
- Fault: it repeats the ends of notes, so a note stops, gaps, then blips again. I saw this in the waveform. My detector flagged 12 cases in Energize tempo-8% (9.99, 22.75, 24.21 s) and 7 in Energize key_up2 (about 2.02, 7.92 s). The other versions had almost none.
- Low sustained notes are less steady than B's or E's.

**E**
- Close to B, but worse in the mids. Sustained mids dip more than 3 dB for 2.8% of the time in key shift (B 0.3%).
- It sometimes loses a hit: Equazion key_up2 6.80 and 7.49 s, Stardust key_down2 1.20 s, Stardust tempo+6% 17.46 s, Stardust tempo-8% 16.85 s.
- Peaks rise up to 2.4 dB.

**A**
- Often clean: it has the lowest average spectral error on tempo. That average hides its real problem.
- It loses kick attacks in fast rolls. In Stardust key_down2 at 9.00, 10.50 and 10.65 s they drop 8–13 dB and are visibly missing from the waveform. Also Equazion key_down2 6.55 and 6.90 s, and Stardust tempo+6% 31.60, 34.36 and 34.65 s.
- It has the least steady low sustain on tempo.

**C**
- Strengths: the smoothest highs, and the steadiest local timing (about 0.5 ms).
- Faults: about half of all mid-range attacks are blunted, by 2.5–4 dB on average and up to 15 dB. Try Equazion tempo+6% 16.57 s and Stardust key_down2 10.21 s. Buzzy, spiky sounds lose their edge.
- It is about 0.5 dB quieter overall, yet peaks grow up to 5 dB. Stardust reached full scale and clipped a few samples.
- **Its speed is slightly wrong.** It runs about 0.17% fast at −8% and 0.07% fast at +6%. Key-down runs about 0.1% slow and key-up about 0.03% slow. At 0.1%, that is roughly 60 ms adrift after a minute. This may be a fixable rounding error, but it matters for a DJ.

**All five:** stereo image and average tone are essentially preserved. I found no gross bass loss or consistent dullness beyond C's softened attacks.

## 3. Disagreements

- Shifting down or speeding up is harder than the reverse, especially for A: 25 damaged key-down hits, none on key-up.
- D's repeats are mostly on Energize when slowed or shifted up.
- E's lost hits are on Equazion and Stardust, not Energize.
- Metrics conflict on C: best for smoothness, worst for attacks. They also conflict on A: good averages, bad worst moments.

## 4. Limits

- Audibility is inferred. A blind listening test is still needed, above all B vs D vs E, and C on pads or vocals.
- There are only three electronic tracks, one 12 s key section each, one shift size and no commercial player to compare with. There is no isolated vocal or piano, where these faults would show most.
- Key files were converted back to original pitch for analysis, so formant or "chipmunk" character was not judged.
- My attack measure favours methods that copy waveform pieces. C's softening is also visible in waveforms, so it is real, but its musical cost is uncertain.
- Several apparent deep bass dips proved to be small timing offsets, so I discounted them.
- I did not test specifically for clicks.

## 5. Good enough for ±2 semitones?

- **B:** probably usable in a mix for this kind of music, but not proven transparent.
- **D and E:** usable, with occasional flaws.
- **A:** not for shifting down, because it drops kicks.
- **C:** no as it stands. The blunted attacks, peak growth and drift rule it out.

B's lead is not a breakthrough. The differences among B, D and E matter less than hearing them on vocals and exposed melodic material.
