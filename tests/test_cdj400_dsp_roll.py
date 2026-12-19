# SPDX-License-Identifier: GPL-2.0-or-later
"""CDJ-400 jog-effect ROLL in the DSP56371 program, run standalone.

The MAIN CPU plays a quarter-beat loop into the DSP, and SHI word 0 then
carries 0x0300 | depth. The DSP turns depth into a ring read rate of about
2^(3 * depth / 256) (P:$15B..$178), so the loop repeats faster: 120 ms becomes
40 ms at depth 0x80. That needs the DSP to take in about 3x the audio. At the
CDJ-400's normal 384-instruction slot budget, or at 1024, the read pointer
overtakes the input. The underrun handler (P:$2C7) then resets the speed and
the output turns into chirps. The core therefore raises the budget while word 0
selects an effect (Dsp56300BoardOps.fx_slot_budget).

Needs the CDJ-400 firmware extract (extract/cdj400/main_unpacked.bin).
"""
import os
import struct
import subprocess
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "extract/cdj400/main_unpacked.bin"


@pytest.fixture(scope="module")
def fx(tmp_path_factory):
    if not MAIN.is_file():
        pytest.skip("CDJ-400 firmware extract missing")
    tmp = tmp_path_factory.mktemp("dsproll")
    subprocess.run(["python3", "-I", str(ROOT / "scripts/dsp/extract_segments.py"), "cdj400",
                    str(MAIN), str(tmp / "seg")], check=True, capture_output=True)
    out = subprocess.run(["bash", str(ROOT / "scripts/dsp/build_fx.sh"), str(tmp / "build")],
                         check=True, capture_output=True, text=True)
    return tmp, Path(out.stdout.strip().splitlines()[-1])


def _repeat_ms(fx, word0, extra_env=None):
    tmp, exe = fx
    env = {k: v for k, v in os.environ.items() if k not in ("CDJ850_DSP_IPS", "CDJ_DSP_FX_IPS")}
    env.update(FX_SRC="2", FX_LOOP_MS="120", FX_CMD_SLOTS="882", FX_FEED_FAST="1")
    env.update(extra_env or {})
    raw = tmp / ("out_%s.raw" % word0)
    segs = [str(tmp / "seg" / ("cdj400_seg%d.frame" % i)) for i in range(1, 5)]
    subprocess.run([str(exe), *segs, word0, "e2", "2.5", str(raw)], env=env, check=True,
                   capture_output=True)
    data = raw.read_bytes()
    n = len(data) // 4
    x = np.array(struct.unpack("<%dh" % (2 * n), data[:4 * n])[0::2], float)
    s = x[int(1.6 * 44100):int(2.05 * 44100)]
    s = s - s.mean()
    f = np.fft.rfft(s, 2 * len(s))
    ac = np.fft.irfft(f * np.conj(f))[:len(s)]
    ac /= ac[0]
    lo, hi = int(0.004 * 44100), int(0.135 * 44100)
    k = lo + int(np.argmax(ac[lo:hi]))
    return k / 44.1, ac[k]


def test_roll_depth_0_plays_the_loop(fx):
    ms, c = _repeat_ms(fx, "0300")
    assert abs(ms - 120) < 1 and c > 0.6, (ms, c)


def test_roll_depth_shortens_the_repeat(fx):
    ms, c = _repeat_ms(fx, "0340")            # rate 2^0.75: 120 / 1.68 = 71 ms
    assert 66 < ms < 74 and c > 0.6, (ms, c)
    ms, c = _repeat_ms(fx, "0380")            # rate about 3: 40 ms
    assert abs(ms - 40) < 2 and c > 0.6, (ms, c)


def test_roll_starves_without_the_effect_budget(fx):
    ms, c = _repeat_ms(fx, "0380", {"CDJ_DSP_FX_IPS": "0"})
    assert c < 0.3, (ms, c)
