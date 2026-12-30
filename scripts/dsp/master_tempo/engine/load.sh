#!/bin/bash
# load.sh NAME SPEED TRACK.raw HOPS [flags]: runs the program in the SH-2A simulator (needs sh-elf-gcc). WORK: scratch folder, FILL: cycles per cache line.
H=$(cd "$(dirname "$0")" && pwd); d=${WORK:-/tmp/mt_load}/b_$1; mkdir -p "$d"; r=$2; t=$(realpath "$3"); h=$4; shift 4; cp "$H"/{engine.c,tab.h} "$d"; SIM=${SIM:-$H/../main_cpu/sh2sim.c}; cd "$d"
sed 's/(1u << 20)/(1u << 23)/' "$SIM" > sim.c; gcc -O2 $PF -o sim sim.c 2>/dev/null
C="sh-elf-gcc -m2a-nofpu -mb"; $C -O2 -fwrapv -ffreestanding -w "$@" -DSTATE -c -o p.o engine.c 2>&1 | grep -i error
(echo '#include "engine.c"'; echo 'S SS;') > st.c; $C -O1 -w -Dplanned_init=xi -Dplanned_push=xp -Dplanned_pull=xq -c -o s.o st.c
sh-elf-gcc -m2a -nostartfiles -Wl,--no-warn-mismatch,-Ttext=0x0DE00000,-e,_planned_init -o p.elf p.o s.o -lc -lgcc 2>&1 | grep -i "error\|undefined"; sh-elf-objcopy -R .stack -R .eh_frame -O binary p.elf p.bin
a() { sh-elf-nm p.elf | awk -v s=_$1 '$3==s{print $1}'; }
for f in ${FILL:-24 48}; do echo "$d $r fill $f: $(./sim p.bin $(a planned_init) $(a planned_push) $(a planned_pull) $(a SS) $(awk "BEGIN{printf \"%.0f\",($r-1)*65536}") $t o.raw $h $f 2>prof.txt)"; tail -2 prof.txt | cut -c1-200; done
