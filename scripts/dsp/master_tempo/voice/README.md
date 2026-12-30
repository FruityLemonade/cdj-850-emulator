# Voice correction for key shifts (prototype, Python)

A key shift moves formants with the pitch, so voices sound smaller or bigger. `formant.fix(y, r)` runs after the shift: it estimates
the spectral envelope and moves it back by the pitch ratio. Best settings so far: `fix(y, r, q=3, lo=150, level=200.)`.
Not in C, load on the MAIN CPU not estimated. Nobody has listened yet.

- `vow.py`: synthetic vowels with a known right answer. Error 5.3 dB without, 3.4 dB with the correction.
- `real.py`, `real2.py`: apply it to the slim key shifts of the four tracks; `round6.py`, `round7.py` letter them for review.

**Review 6** (summary; without / centre only / half strength on both channels): the centre-only version was closest on voices but
changed the stereo width (up to +8.5 dB sides on Stardust) and lost up to 1 dB in the voice range; half strength was a subtle compromise.
Fixed by treating left and right alike and holding the loudness.

**Review 7** (summary; without / corrected / corrected up to 4 kHz only), 2 semitones up and down:
- Rainbow (vocals): corrected closest in 31 of 31 seconds. 250 Hz-4 kHz error 3.2 to 1.9 dB, 4-10 kHz 5.8 to 3.5 dB. "Probably audible in
  direct comparison but subtle."
- Energize, Equazion 4: no real difference. Loudness, bass and drum attacks unchanged.
- Stardust (synths): harm. Single notes are turned down about 5 dB (key down 24.5 s, both directions from 29 s) and 4-9.5 kHz narrows by 3-4 dB.
- Advice: an option for vocal passages, not always on.

Next, if Julius hears a benefit: switch it on only for voice-like sound, then C and a load estimate.
