# Blind reviews 8 and 9: pinned (2026-12-30, condensed from the reviewer's reports)

Measured, nobody listened. Four tracks; -16/+16/-40/+50 % and key +-2 semitones. Reviewers saw letters only.

**Round 8** (A Bungee, B Rubber Band, C stock, D slim, E pinned before the fix)
- Moderate changes: slim, pinned, stock, Bungee, Rubber Band. Extremes: slim and pinned close (slim for tone, pinned for hats), then stock and Bungee, then Rubber Band.
- Median hat error, moderate / extreme (ms): Bungee 0.5/0.5, Rubber Band 0.6/1.0, stock 3.2/4.4, slim 2.5/3.4, pinned 0.5/1.4. Both libraries soften attacks (about 1.4 ms slower rise).
- Pinned's fault: a dip at 280-430 Hz, about 1.5-2 dB, where its two bands meet. Fixed for round 9 (`steer`, `lev`).

**Round 9** (A slim, B pinned before the fix, C pinned with the fix, D stock)
- Moderate: slim slightly ahead of pinned (low confidence), old pinned, stock. -40 %: slim, pinned, old pinned, stock. +50 %: pinned level with or ahead of old pinned, slim, stock clearly last.
- The dip is gone (within about 0.3 dB), with no real price found.
- Hats, moderate, rms / median / worst (ms): slim 4.4/2.9/16, pinned 4.8/1.3/24, stock 4.2/3.2/17. So the typical hit is tighter, but a few hits miss by a lot, and rms does not improve.
- Pinned's faults: kick and top come apart by more than 5 ms on 10 % of hits (slim 2 %); peaks grow up to 4-5 dB; at -40 % bass holes 17.5 % of the time (slim 10.4 %), sub-bass about 3 dB low.
- Vocals: slim cleanest at moderate and -40 % (moderate confidence), narrowly at +50 %.
- Next fix: keep the bass in step with the top at each kick; find the hits the detector misses.
