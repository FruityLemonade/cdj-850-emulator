# Round 16: lighter vocals, gentler limiter

- The voice vocoder now runs at a quarter of the sample rate (512 points at 11 kHz instead of 1024 at 22 kHz, same length in time) and covers 350 Hz to 4.3 kHz instead of 7 kHz.
  Above that, voices use the joins, like the drums.
- Limiter: the last 1 dB of a peak is rounded off instead of turned down. In a calculation on Stardust this cuts the average level drop from 0.35 to 0.21 dB and the worst 1 % from 3.7 to 2.8 dB.
  The peaks themselves come from the stretched bass and kick meeting at new phases; steering the bass phase did not lower them.
- Output delay 315 samples (7.1 ms). Simulated and PC output are equal byte for byte.

## Load, simulated at 200 MHz, never measured on a player
Without music decoding and key resampling. Line fill 24 / 48 cycles. Vocals: Rainbow; drums: Equazion 4.

| | -42 % | -16 % | +16 % | +24 % | +50 % |
|---|---|---|---|---|---|
| Vocals, round 15 | 65 / 83 % | 69 / 89 % | 78 / 99 % | 80 / 101 % | not measured |
| Vocals, now | 50 / 62 % | 53 / 66 % | 60 / 74 % | 62 / 76 % | 69 / 85 % (joins only: 43 / 52 %, measured in round 15) |
| Drums, now | | | 34 / 42 % | | |

Output buffer needed for vocals: under 6 ms in all these runs.

## Blind review (measurements and spectrograms, nobody listened)
| Case | Ranking |
|---|---|
| Rainbow vocals -42 % | **lighter**, round 15, stock |
| Rainbow vocals +2 semitones | lighter and stock close, round 15 last |
| Rainbow start -16 % | stock and lighter close, round 15 last |
| Equazion 4 -40 % | round 15 = lighter (identical), stock far behind |
| Energize -2 semitones | lighter = round 15, stock last |
| Stardust +2 semitones | all close (low confidence) |
| Rainbow vocals +50 % | stock and joins only level, vocoder just behind (low confidence) |

Open: vocal partials still a little glassy up to 4.3 kHz, with a measurable change of texture above; short drops at 160-400 Hz (4.06 s in case 1; 1.22 and 1.65 s in case 3);
Stardust still sags 1.4 to 1.7 dB around its biggest hit.
