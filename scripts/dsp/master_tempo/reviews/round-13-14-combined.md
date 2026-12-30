# Round 13 review and round 14 candidate (2026-12-30)

**What Julius heard** (this outranks the measurements): on Rainbow vocals at -42 %, `mix` (round 12) beat round 10 and slim but sounded slightly metallic; round 10 was best on Equazion 4 at -40 %;
slim was scratchy in both. In round 13, clip 1, A and B both beat `mix`; the other clips all sounded decent. No preference between A and B.

**Blind review 13** (A `split`, B slim, C `steady` = version A, D `pulse` = version B, E `mix`; condensed)
- Scratchiness: `steady`, `pulse` and `mix` clean (0.3-0.7 bursts/s in held notes), slim 2.7, round 10 4.5. This matches Julius; earlier reviews gave it too little weight.
- Voices overall: `steady` and `pulse` level, then `mix`, slim, round 10 (medium confidence).
- Faults of `steady`: consonants 2-3 dB softer (6 dB at -42 %), voice pulses 22 % shallower, 1 dB low at 250-350 Hz, change of character on Stardust.

**Round 14, chosen candidate** (`blend(x, r, cons=7, ov=4)` with `lock.FAST[0] = 1`): `steady`, because `pulse` costs more and was not clearly better.
Consonants restart the vocoder above 3.2 kHz; vocoder overlap 4 instead of 8; joins searched coarse to fine. Blind review below.
Peaks still rise by up to about 5 dB (Stardust), so it needs headroom or a limiter.

**Blind review of the round 14 candidate** (59 files: `final`, `steady`, round 10 `split`, stock)
- Voices up to +-16 % and in key shifts: `final` level with `steady`, ahead of stock, round 10 last. At -40/-42 % no clear winner: `final` has hardly any splices but blurs, round 10 is crisper but spliced.
- Drums: `final` level with round 10, both far ahead of stock (high confidence).
- Faults of `final`: 2.8-4 kHz down 1.5-1.7 dB, 250-500 Hz down 0.5-1.1 dB, voice pulses 26-34 % shallower at -40/-42 %, peaks up to 5.4 dB higher.

**After the review** (measured on one voice passage, not listened to): the vocoder's frequency now comes from its phase advance (`adv=True`) and the live level correction is replaced by fixed gains
(`sumlev=()`). The dip at 2.8-4 kHz shrinks to 0-0.5 dB and the one at 250-350 Hz disappears; streaks, consonants and pulses are unchanged. Two transforms per frame instead of four. `b4.py`.
Voice pulses at strong slowdown and the higher peaks are still open.

**35 KB of on-chip RAM is not free.** The high-speed bank holds the MP3 decoder's buffers, PCM blocks and an RTOS pool; about 4 KB is usable, and only through the pool. Source: cdj850-modding.md in cdj-850-mods
(earlier emulator runs, not repeated here). The figures below keep all data in main memory.

**Load on the SH7263, own estimates** (`voiceload.sh`; 200 MHz; range = line fill 24 to 48 cycles; never measured on a player)
| part | average | worst 11.6 ms |
|---|---|---|
| drums, Energize at 0.84, 14 joins/s | 23-26 % | 33-37 % |
| voice part alone, 0.58 | 48-65 % | 54-73 % |
| voice and drum parts together, 0.58 | 55-73 % | 65-84 % |
| together, 1.12 | 63-82 % | 75-95 % |
| together, 1.5, 25 joins/s | 73-91 % | 80-100 % |
- The C vocoder's sound was compared with the source: flat within 0.7 dB at speed 1.0, except +2 dB around 330-370 Hz; 0-1 dB low at 0.58 and 1.12. It was not compared sample by sample with the Python version.
- The drum figure uses real detection, a real join search and one paste per output, but joins at fixed intervals and no pinning, so `-DDRUM` output is not meant to be listened to.
- Not included: restarts at hits, choosing between the parts, limiter, decoding, key resampling.
- One vocoder frame takes 4.6-6.5 ms in one go, longer than one 2.9 ms block. It needs to be spread out or buffered.
