#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Build fx_harness: the emulator's DSP56300 core run standalone (no QEMU),
# using the same stubs as tests/test_cdj850_dsp.py.  usage: build_fx.sh <builddir>
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); root=$(cd "$here/../.." && pwd)
out=${1:?builddir}; mkdir -p "$out/qemu"; : > "$out/qemu/timer.h"
python3 -I - "$root/tests/test_cdj850_dsp.py" "$out" <<'PY'
import re, sys
src = open(sys.argv[1]).read(); out = sys.argv[2]
common = re.search(r'COMMON = r"""(.*?)"""', src, re.S).group(1)
audio = re.search(r'AUDIO = r"""(.*?)"""', src, re.S).group(1)
audio = re.sub(r"static void cdj_host_audio_put\(.*?\n", "static void cdj_host_audio_put(CdjHostAudio *a, int16_t l, int16_t r);\n", audio)
audio = audio.replace("static CdjHostAudio *cdj_host_audio_open(const CdjHostAudioCfg *cfg) { return NULL; }",
    "static CdjHostAudio dummy_sink;\nstatic CdjHostAudio *cdj_host_audio_open(const CdjHostAudioCfg *cfg) { return &dummy_sink; }")
open(out + "/cdj_common.h", "w").write(common)
open(out + "/cdj_host_audio.h", "w").write(audio)
PY
cc -std=gnu11 -O2 -DDSP_TEST_COMMON -I "$out" -I "$root/hw/cdj/common" "$here/fx_harness.c" -o "$out/fx" -lm
echo "$out/fx"
