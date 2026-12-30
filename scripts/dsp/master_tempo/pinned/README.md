# Pinned: hits stay put, only the gaps are stretched (offline prototype)

Every detected attack is placed at its exact output time and played untouched. Only the sound between attacks is stretched:
phase vocoder below 350 Hz, restarted at each kick; a few well-matched joins above. `steer` leans the bass phases towards the
upper path so both meet in step, `lev` holds the level around the crossover.

- `lock.py` the algorithm; settings used in the last review: `NEW` in `round9.py`
- `ev.py`, `sweep.py`, `settings_example.py` measuring and comparing settings; `overlay.py` the hit overlay
- `round8.py`, `round9.py` lettered review clips; `clips9.py` listening clips
- `round10.py`, `clips10.py`, `tail.py` (big misses, bass-top separation), `c13-c15.py`: second version; current best settings are `split` in `round10.py`
- `mix.py` third version (smooth held notes), `tonal.py` first try, `streak.py` and `specs.py` splice streaks, `round11.py`, `round12.py`
- Results: `../reviews/round-11-12-smooth-notes.md`, `../reviews/round-8-9-pinned.md`, `../reviews/round-10-pinned.md`

Scripts expect decoded tracks and helpers in a scratch folder (`/tmp/w`, `/tmp/x`), as in the earlier rounds. Not real-time, needs
look-ahead, and its load on the player has not been estimated. Real tracks are never committed.
