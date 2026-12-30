# Master Tempo prototypes

Python prototypes of a better time-stretcher for the CDJ-850 DSP. Goal: Master Tempo clean enough
for key shifting. **No firmware exists yet**; Julius compares by ear first.

## Where the work stands
Loop: blind review of rendered clips, a coder fixes the criticisms, the clips are reviewed again.

| Name | Code | State |
|---|---|---|
| Stock | firmware's own DSP program, run by `fx_harness.c` | second in review 1, fourth in review 2: loses kicks in fast rolls |
| Option 2, waveform matching | `algs.wsola2(x, rate, wp=10)` | first in review 1, near tie for second in review 2 |
| Option 3, phase vocoder | `algs.pv2(x, rate, split_reset=True)` | tied last: soft attacks |
| Combined bands | `algs.hybrid2(x, rate, fc=150)` | tied last, dropped |
| Planned splicing | `algs2.cand1(x, rate)` | **first in reviews 2, 3 and 4** |
| Slim planned splicing | `main_cpu/planned.c` (C) | **level with the full one in review 5, current candidate**, about 24-31 % of the MAIN CPU by estimate |
| Planned splicing, spectral join below 1 kHz | `algs2.cand2(x, rate)` | near tie for second in review 2: weaker mids and some hits |

`reviews/` holds each review and coder report. Nobody has judged the versions by ear yet.

See also `reviews/related-cdj350-bass-apart.md`: a similar method that runs on the MAIN CPU instead of the DSP.

Key-shifted voices: `voice/` holds an optional tone correction, promising on vocals but harmful on synths (reviews 6 and 7 in its README).

**Next steps**
1. Julius listens. No firmware before that.
2. Done: `cand1` slimmed for the MAIN CPU instead of the DSP, see `main_cpu/README.md`. Next is a hook in MAIN, tested in the emulator.
3. Round 3 tested a vocal break: `cand1` first again, but a light roughness at each splice remains on held notes.
   If Julius hears it, that is the next quality target.
4. Still untested: piano, larger shifts, and tempo plus key together.

## Running
The scripts expect one flat scratch folder (the originals ran in `/tmp/w` and `/tmp/coder`), so copy
them there and adjust the paths. Python needs numpy, scipy, numba and soundfile.
- **Input:** `in_<track>.raw`, 46 s of s16le stereo at 44.1 kHz. Source starts: Equazion 4 at 94 s,
  Energize at 121 s, Stardust at 45 s, Rainbow in the Sky at 124 s.
- **Stock:** build `fx_harness.c` with `../build_fx.sh` as `fxw`, extract the segments with
  `../extract_segments.py`, then `run.sh seg <tempo %> in.raw out.raw <seconds>`. It needs the
  addressing fix of PR 92, or stock sounds worse than a real deck. The output has left and right swapped.
- **Clips:** `render.py` (tempo) and `key.py` (key shift: stretch by the inverse ratio, then resample).
  `blind.py` gives them random letters for a reviewer. `round2.py` renders and letters round 2,
  with Rubber Band (`pip install pedalboard`) as a yardstick; `round3.py` does the vocal break and `round4.py` adds Bass apart, built with gcc from their repository. `round5.py` compares the slim version.
- **Measures:** `ev.py` and `mets.py`; the reviewer's own are in `review/`, `review2/`, `review3/`, `review4/` and `review5/`; `syn.py` uses synthetic tones.

Tracks, clips and firmware are private: never commit them.

## Latest: pinned (rounds 8 and 9)

Voice correction was dropped (Julius prefers music without it). `pinned/` is a new prototype that keeps every detected hit in its exact place.
Typical hats and kicks are tighter than slim's, best at +50 %, but slim still has cleaner bass and vocals. See `reviews/round-8-9-pinned.md`.

Round 10 (second version of pinned): now level with or slightly ahead of slim on drums and extremes; slim still first on bass and vocals. See `reviews/round-10-pinned.md`.

Rounds 11 and 12 (held notes without splices): the streaks go, but the blind reviews rank it below round 10 on drums and below slim on voices. See `reviews/round-11-12-smooth-notes.md`.

**Current candidate (round 14):** round 10 for drums, one steady vocoder for voices (`pinned/blend.py`). Julius's ears, review 13 and the load estimate: `reviews/round-13-14-combined.md`. No firmware.

**Newest (round 15):** the same sound as one complete C program, `engine/` (start with its README). Results, load and open faults: `reviews/round-15-c-version.md`. Still no firmware, by Julius's wish.

**Round 16:** vocals cost about a quarter less, limiter gentler: `reviews/round-16-lighter-vocals.md`.
