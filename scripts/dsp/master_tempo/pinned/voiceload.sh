#!/bin/bash
# Load of the voice and drum parts on a simulated SH7263: voiceload.sh SPEED TRACK.raw [extra compiler flags, e.g. -DDRUM -DMID -DJOINS=25]
# TRACK.raw is 16-bit little-endian stereo, 44.1 kHz. Needs python3 with numpy and scipy, gcc and sh-elf-gcc.
set -e; H=$(cd "$(dirname "$0")" && pwd); r=$1; t=$(realpath "$2"); shift 2; d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
"${PYTHON:-python3}" "$H/voiceload_gen.py" > "$d/vt.h"; cp "$H"/{voiceload.c,drumload.h} "$d"; cd "$d"; gcc -O2 -o sim "$H/../main_cpu/sh2sim.c"
C="sh-elf-gcc -m2a-nofpu -mb"; $C -O2 -fwrapv -ffreestanding "$@" -c -o p.o voiceload.c
(echo '#include <stdint.h>'; sed -n '/^typedef struct { int n, na/,/} S;/p' voiceload.c; echo 'S ST;') | $C -x c -c -o s.o -
sh-elf-gcc -m2a -nostartfiles -Wl,--no-warn-mismatch,-Ttext=0x0DE00000,-e,_planned_init -o p.elf p.o s.o -lc -lgcc 2>/dev/null; sh-elf-objcopy -R .stack -R .eh_frame -O binary p.elf p.bin
a() { sh-elf-nm p.elf | awk -v s=_$1 '$3==s{print $1}'; }
for f in 24 48; do echo "speed $r, line fill $f cycles"; ./sim p.bin $(a planned_init) $(a planned_push) $(a planned_pull) $(a ST) $(awk "BEGIN{printf \"%.0f\",($r-1)*65536}") "$t" o.raw 400 $f; done
