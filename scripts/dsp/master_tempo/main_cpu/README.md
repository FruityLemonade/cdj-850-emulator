# Slim planned splicing for the MAIN CPU

`planned.c` is `algs2.cand1` as streaming integer C, sized for the SH7263 (SH-2A, 200 MHz). It is a prototype:
**it is not in any firmware and has never run on a deck or in the emulated player.** Blind review 5 found no quality difference
from the Python original (`../reviews/round-5-slim.md`).

| | |
|---|---|
| Load, estimated by `sh2sim` | 24-31 % of the CPU on four tracks at +6 %, -8 % and +-2 semitones; 33.5 % with slow memory (line fill 96 cycles, one case) |
| Short peaks | up to 100 % over 11.6 ms, when a forward splice needs new input: the caller needs an output buffer |
| Memory | about 108 KB of state, 10 KB of code and tables, 2 KB of stack |
| Look-ahead | 33 hops of 128 frames, 96 ms |

The load covers the stretch alone, not decoding, the resampling for a key shift or the rest of the player, and each case ran only
the first 4.4 s of the track. `sh2sim` is our own instruction counter with a simple cache model, not checked against hardware.
Its output matched the PC build bit for bit on the one case compared (Stardust, 2 semitones down).

What made it cheaper (first straight port: 134 %)
- Match cost of each lag kept per hop, and planning stops as soon as a later splice is known to be better.
- Decisions every 128 frames instead of 64; the 900-5000 Hz band compared on every 8th sample instead of every 4th.
- Low bands filtered at a quarter of the rate; low band compared at every second lag; attack detector uses the 180 Hz band.
- Outside a crossfade the output is the input, bit for bit.

Running (needs gcc; for the load also gcc-sh-elf and awk)
    python3 gen.py > tables.h        # needs numpy and scipy
    gcc -O2 -fwrapv -o planned planned.c host.c -lm && ./planned 1.06 in.raw out.raw
    ./sim.sh 1.06 in.raw out.raw 1500
The speed for a key shift is the inverse pitch ratio. `../round5.py` renders the review clips.

Next: the hook in MAIN between decoder and DSP, tested in the emulator with all other load. Not before Julius has listened.

Knobs tried after review 5 (`meas2.py`, 16 cases, measured only; not re-reviewed): 2-3 times the weight on attack timing, splice cost,
bass match or fade length changes the spectral error by under 0.5 dB. Attack timing scatter goes from 3.9 to 3.5 ms at best. Weighting drift 3 times
costs up to 2 dB. So the tuning is near its limit; a clearer gain needs a new idea. Bass apart by the same measures: 1 to 2.6 dB more
spectral error, and more than 3 dB missing at 450-850 Hz 1.1 % of the time against 0.0 %.
