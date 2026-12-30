# Independent blind review, round 3: vocal break (2026-12-30)

One new track, "Rainbow in the Sky", which was not used for tuning. A new reviewer who saw only letters. Key, added afterwards: **A = planned splicing with spectral join (`cand2`), B = planned splicing (`cand1`), C = option 2 (`wsola2`), D = Rubber Band (library, as a yardstick), E = stock.**
The text below is the reviewer's own, unchanged.

---

**1. Verdict**

I found no transparent version and no decisive winner. These are measurements, not listening.

- **Tempo change:** B, then A close behind, then C, then E. D belongs near the bottom, or near the top if you prefer smoothness to presence.
- **Key shift ±2:** same order. B leads A and C only slightly.
- **Confidence:**
  - High that D is a different kind of sound from the rest.
  - High that E is the least steady of the four splicing versions.
  - Moderate that C is behind A and B, mainly because of its bass.
  - Low on B over A. That gap is marginal and probably inaudible in a mix.
- **Audibility:** D versus the others should be audible. E's bass and pad unsteadiness is probably audible. A, B and C differ marginally on the voice.

A, B, C and E behave like splicers: they copy the waveform and jump, typically by about 14 ms. D behaves like a spectral resynthesis.

**2. Each version**

**B: best compromise**
- It has the fewest splices, about 4/s at +6%, 5.5/s at -8% and 7.5–8.5/s in key shift.
- Voice pulse structure and percussion peaks are preserved.
- Voice level error at 900–1800 Hz is 0.62 dB (+6%), 0.78 (key up) and 0.89 (key down). A has 0.83, 1.10 and 1.32.
- Fault: each splice disturbs partial pitch by about 2.6 cents, against 0.5 elsewhere, and fills the gaps between harmonics by 6–9 dB. This suggests a recurring light roughness.
- Check: key_up2 17.7 and 19.3 s; key_down2 17.5 and 20.5 s; tempo-8% 19.3 and 21.0 s.

**A: practically B's equal**
- Steady bass, intact attacks, slightly gentler splices (2.2–2.3 cents).
- It is measurably worse than B in the voice midrange, especially key down.
- Check: key_down2 4.9, 14.4 and 20.6 s; key_up2 6.2 and 20.5 s.

**C: voice similar to A and B, bass worse**
- 40–75 Hz level wobble is about three times that of A and B (0.32–0.44 dB median, against 0.12–0.16). Worst moments reach about 10 dB, against 4–6.
- It splices more often, about 8.5–10/s in key shift.
- Check: key_up2 6.2 and 1.2 s; key_down2 26.3 and 9.6 s; tempo-8% 28.7 s.

**D: smoothest, least real**
- Best voice pitch tracking: 0.5–0.8 cents median error against 1.5–2.7. It also has the steadiest bass, the steadiest stereo balance and no splices.
- But the voice's pulse pattern is largely scrambled. Correlation with the original is 0.50 (others 0.95–0.97), and pulse depth is 79–81% of the original (others 99–102%). My deliberately phase-scrambled control scored 0.39 and 76%. Expect a phasey, distant, softened voice.
- Weaker partials wobble 4–5 dB, against 2–3 for the others.
- Constant fill between harmonics is about 6–8 dB, against 1–4 typical for the others.
- Percussion attacks lose about 1 dB, up to 2.5 dB on the worst tenth.
- Its speed is wrong by about 0.07% (+6%), 0.17% (-8%), 0.03% (key up) and 0.10% (key down). At -8% that is roughly 100 ms per minute, which would pull a beatmatched mix apart. **This is a real defect whatever the tone.**
- Check: key_up2 11.7 and 4.9 s; key_down2 11.7 and 16.4 s; percussion after 29 s.

**E: good timing, unsteady tone**
- Timing wanders least (0.5–0.7 ms spread, against 0.9–1.8 for A–C).
- It has the worst strong-partial wobble. On pads it is about 2.2 dB in key shift, against about 1.0–1.2 for A and B. On vocals it is about 2.6 against 1.6–2.0.
- Bass wobble is 0.3–1.0 dB median.
- The bass is apparently spliced separately from the mids and is often tens of ms out of step.
- Check: key_down2 4.1, 4.9 and 6.2 s; tempo-8% 21.0 and 25.2 s; key_up2 12.4 s.

**3. Tempo versus key**

- The order barely changes. Key shifting simply needs more correction, so splices are roughly 1.5–2 times as frequent and everything gets worse.
- Key down generally damages the voice more than key up.
- B's midrange lead over A is clearest in key shift. C nearly ties B on the voice there but keeps its bass fault.
- D's speed error is worst at -8% and smallest in key up.

**4. Limits**

- Metrics genuinely disagree about D. Smoothed level, pitch and stereo measures favour it. Pulse shape, weak partials and attacks count against it. Only listening can settle that preference.
- Pulse and waveform measures favour splicers. Averages hide splice bursts.
- Some "worst moments", around 6.2, 19.3 and 20.5 s in the source, are hard for every version. My level metric exaggerates errors in brief gaps.
- I could not establish whether consonants are audibly doubled. Percussion timing jitter and 75–130 Hz results were too ambiguous to rank.
- I saw no evidence of added clicks, but the test was crude.
- This is one song, one singer and one passage with repeated phrases. The voice is mixed with pads, so voice-only pitch is uncertain. There is no outside high-quality benchmark.

**5. Good enough for ±2 semitones?**

**Probably usable in a club mix with A or B, key up more safely than key down. Not good enough to call clean on an exposed vocal.** Expect light recurring roughness on held notes, plus shifted formants. D avoids splices but probably sounds phasey, and its speed must be fixed first. I would not choose C or E over B here. Before deciding, do a blind B/A/D listen on key_down2, 14–21 s.
