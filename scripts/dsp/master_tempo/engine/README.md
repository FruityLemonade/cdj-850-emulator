# Complete C version of the combined Master Tempo

Runs on a PC and turns a track into a sound file. **Not firmware, not hooked into any player image**
(Julius, 2026-12-30: "dont build any firmware yet").

- `engine.c`: everything in integer arithmetic: drums (hits pinned, few joins), bass vocoder, voice vocoder, restarts at hits, limiter.
  `planned_push` takes 128 frames, `planned_pull` gives 128. It looks about 2.7 s ahead in the source; output delay 315 samples (7.1 ms).
- `python gen.py > tab.h` makes the tables (`fl.py`: the bass filters), then `gcc -O2 -fwrapv -o host host.c`, then `./host SPEED in.raw out.raw` (s16le stereo 44.1 kHz).
- `load.sh` runs it in the SH-2A simulator. The simulated output equals the PC output byte for byte.
- `cmpr.py`, `round15.py`, `round16.py`: comparison with the prototype `../pinned/blend.py`, and the listening clips. They have scratch paths in them.

Switches: `VMAX` (above +25 % voices use joins only, `-DVMAX=999999` keeps the vocoder), `LK` and `LREL` (limiter look-ahead and release), `STEER`.

Review, faults fixed and load: `../reviews/round-15-c-version.md` and `../reviews/round-16-lighter-vocals.md`.
