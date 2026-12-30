# Round 15: the complete C version

Two blind reviews (measurements and spectrograms, nobody listened): stock, round 14 prototype and C version in shuffled order, seven cases.

| Case | Review 1 | Review 2, after fixes |
|---|---|---|
| Rainbow vocals -42 % | round 14, C, stock | **C**, round 14, stock |
| Rainbow vocals +2 semitones | stock, C, round 14 | C and stock level, round 14 |
| Rainbow start -16 % | stock, round 14, C | stock, then round 14 and C |
| Equazion 4 -40 % | round 14 and C close, stock far behind | round 14 = C, then stock |
| Energize -2 semitones | round 14, C, stock | round 14 and C close, stock |
| Stardust +2 semitones | round 14, stock, C | round 14 = stock, C last (limiter) |
| Rainbow vocals +50 % | joins only, then vocoder and stock | vocoder, then stock and joins only |

The two reviews disagree on +50 %, so ears must decide. Voices stay slightly phasey: pulse depth about 2.6 against 3.0 in the source; stock keeps it but doubles hits and splices.

Fixed after review 1
- Short level drops at 160-420 Hz in voices. Cause: bass part and upper part cancel at the 350 Hz border. The bass phase now leans towards the upper part (`STEER`).
- Faint tones near multiples of 2.76 kHz. Cause: weak interpolation filter of the bass part. Now -64 dB or lower for test tones; review 2 found none.
- Limiter now bends over two blocks and lets go faster.

Fixed after review 2, measured only, **not reviewed again**
- A voice note near 350 Hz lost 10 to 18 dB for 0.2 s at -16 %. During voices the bass now leans towards the voice vocoder as well.
  Time with a drop over 3 dB on Rainbow: 0.2 % at -42 % (round 14: 6.0 %), 0.1 % at -16 % (1.2 %).
- Boost at the border reduced; bands between 60 Hz and 1 kHz are within 0.6 dB of the source.

Open: the limiter lowers Stardust's big hits by up to about 4 dB (average 0.3 to 0.4 dB), because the stretched bass and kick add up to higher peaks than in the source.

## Load, simulated at 200 MHz, never measured on a player
Whole program with limiter and restarts, without music decoding and key resampling. Line fill 24 / 48 cycles.

| | -42 % | -16 % | +16 % | +24 % | +50 % |
|---|---|---|---|---|---|
| Drums (Equazion 4) | 34 / 41 % | | 34 / 42 % | | 45 / 54 % |
| Vocals (Rainbow) | 65 / 83 % | 69 / 89 % | 78 / 99 % | 80 / 101 % | 43 / 52 % (joins only) |

Output buffer needed: up to 8 ms at 24. At 48, vocals above about +16 % do not keep up. This needs a real measurement or less work before it can run on a player.
