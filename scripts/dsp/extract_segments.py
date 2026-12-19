#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Write the four DSP56371 SHI boot segments of a prepared MAIN image.

usage: extract_segments.py {cdj850|cdj400} <main_unpacked.bin> <outdir>

<model>_segN.frame  the raw SHI frame (BE count, BE address, BE words), as MAIN sends it
<model>_segN.be24   the payload words only, for dis563.py
"""
import os
import sys

SEGS = {
    "cdj850": (0x0C000000, [0x0C155B28, 0x0C155B49, 0x0C155C45, 0x0C1566CB]),
    "cdj400": (0x31000000, [0x3108DC88, 0x3108DCAC, 0x3108DDBC, 0x3108E844]),
}

model, image, outdir = sys.argv[1:4]
base, addrs = SEGS[model]
m = open(image, "rb").read()
os.makedirs(outdir, exist_ok=True)
for i, a in enumerate(addrs, 1):
    o = a - base
    count = int.from_bytes(m[o:o + 3], "big")
    frame = m[o:o + 6 + 3 * count]
    open(os.path.join(outdir, f"{model}_seg{i}.frame"), "wb").write(frame)
    open(os.path.join(outdir, f"{model}_seg{i}.be24"), "wb").write(frame[6:])
    print(f"{model} seg{i}: 0x{a:08x} {count} words")
