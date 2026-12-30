# Round 13 review and round 14 candidate (2026-12-30)

**What Julius heard** (this outranks the measurements): on Rainbow vocals at -42 %, `mix` (round 12) beat round 10 and slim but sounded slightly metallic; round 10 was best on Equazion 4 at -40 %;
slim was scratchy in both. In round 13, clip 1, A and B both beat `mix`; the other clips all sounded decent. No preference between A and B.

**Blind review 13** (A `split`, B slim, C `steady` = version A, D `pulse` = version B, E `mix`; condensed)
- Scratchiness: `steady`, `pulse` and `mix` clean (0.3-0.7 bursts/s in held notes), slim 2.7, round 10 4.5. This matches Julius; earlier reviews gave it too little weight.
- Voices overall: `steady` and `pulse` level, then `mix`, slim, round 10 (medium confidence).
- Faults of `steady`: consonants 2-3 dB softer (6 dB at -42 %), voice pulses 22 % shallower, 1 dB low at 250-350 Hz, change of character on Stardust.

**Round 14, chosen candidate** (`blend(x, r, cons=7, ov=4)` with `lock.FAST[0] = 1`): `steady`, because `pulse` costs more and was not clearly better.
Consonants restart the vocoder above 3.2 kHz; vocoder overlap 4 instead of 8; joins searched coarse to fine. Not blind-reviewed again.
Peaks still rise by up to about 5 dB (Stardust), so it needs headroom or a limiter.

**Load on the SH7263, estimate only** (`voiceload.c`, run in `../main_cpu/sh2sim.c`; 200 MHz)
- Voice part, all data in main memory (line fill 48 cycles): 110-112 %. Does not fit.
- Same with 35 KB of working data in on-chip RAM: 61 % (72 % with line fill 96). Not checked: whether the firmware leaves that much on-chip RAM free. Simulated with a patched copy of `sh2sim.c` that skips the cache for that range.
- `voiceload.c` has the right amount of work, but its sound has not been compared with the Python version. Not included: hits, hats, bass restarts at hits, decoding, key resampling.
- Drum part: about 2 million correlation steps per second for the joins; not yet written in C, so no load figure.
