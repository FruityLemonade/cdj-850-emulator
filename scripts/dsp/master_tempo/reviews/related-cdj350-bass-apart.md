# Related work: "Bass apart" (irvingjrrr-debug/cdjs-350-mod, 9de82dc, read 2026-12-30)

GPL-2.0-or-later, as here. Their C code was run on our four tracks for `round-4-bass-apart.md`: blind, it ranked
below `cand1`, level with stock, mainly for level holes near its 630 Hz band join.

- **Method:** waveform splicing, like `cand1`, but split at 600 Hz. Treble repeats are short (about 7 ms), bass
  about 14 ms, treble avoids repeating or skipping a hit (rise above 2 kHz), and a badly matching crossfade gets
  its level made up. Speed range -40 to +16 %.
- **Where it runs:** on the MAIN CPU, before the DSP, which then plays at 1x. Their estimate is 19-24 % of the CPU;
  whole deck 54-55 % with a 320k MP3 at +16 %, 78 % with slow memory. Emulator only, never on a real deck.
- **Ratings:** one listener, six pop tracks, versions labelled. At -6 %: Bass apart 4.3, Bungee 4.3, stock 3.3.
  Their first WSOLA measured better than stock but got 2.3 against 3.0 when slowing down, so measures alone misled.
- **Caution:** their stock figures were made on 25 December with the emulator, before the PR 92 fix existed. Their
  finding that stock always jumps a fixed 15.6 ms is what that bug causes, so stock was probably rated too low.

Ideas to take over
1. Move the stretch to the MAIN CPU; the CDJ-850 has the same CPU, DSP and SDRAM. Key shift could then be: MAIN
   stretches, the DSP changes the speed without Master Tempo (our inference, untested).
2. Keep all bands together, as `cand1` does. Shorter treble repeats when slowing down, and judge slow tempos first.
3. Their early-exit, quarter-rate search is a model for shrinking `cand1`.
