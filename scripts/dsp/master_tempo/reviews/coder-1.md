# Coder report, round 1 to 2 (measurements only, nobody listened)

Reviewer's scripts rerun, mean of 3 tracks, each cell tempo / key shift, lower is better. C is `wsola2(wp=10)`.

| | Stock | C | cand1 | cand2 |
|---|---|---|---|---|
| Mid hit wander, 95th pct (ms) | 8.0 / 8.6 | 10.3 / 14.5 | 8.9 / 8.2 | 9.5 / 11.8 |
| Treble hit wander (ms) | 11.7 / 13.2 | 12.7 / 9.2 | 8.8 / 8.5 | 10.1 / 9.3 |
| Bass pitch disturbed (%) | 4.0 / 2.4 | 3.1 / 4.7 | 1.1 / 1.5 | 1.1 / 1.5 |
| Bass dips (%) | 1.0 / 0.6 | 0.44 / 0.63 | 0.20 / 0.45 | 0.28 / 0.41 |
| Treble hits losing >3 dB (%) | 0.9 / 2.6 | 0.25 / 0 | 0 / 0.63 | 0 / 0 |
| Dirt around steady tones (dB) | 3.2 / 1.5 | 1.2 / 1.2 | 0.7 / 0.8 | 0.4 / 0.8 |
| Bass/mid >8 ms apart (%) | 6.3 / 7.1 | 5.4 / 5.9 | 4.2 / 2.9 | 3.7 / 2.9 |
| True-peak growth (dB) | 0.6 / 0.6 | 0.45 / 0.40 | 0.50 / 0.56 | 0.81 / 0.79 |

- `hybrid2` was dropped: independent band phases lose 0.5-2 dB at 120-180 Hz.
- Unsolved: jumps up to 19.5 ms remain; dense chords stay rough; a steady pad with sub is still far cleaner in the phase vocoder.
- cand2 grows peaks up to 2.5 dB on one track, and is weaker than C in the mids at rates 0.8 and 1.25.
- Tuned on the same three tracks, so overfitting is possible.
- DSP estimates, not measured: look-ahead about 95 ms (cand1) and 105 ms (cand2); the mismatch table takes about 35K words plus 11K for audio, so neither fits yet; the full search could need 75-150 MIPS without pruning.
