#!/bin/bash
# sh.sh name speed track hops flags
d=/tmp/en/b_$1; rm -rf $d; mkdir -p $d; cp /tmp/en/{engine.c,tab.h} $d; cd $d; r=$2; t=$3; h=$4; shift 4
sed 's/(1u << 20)/(1u << 23)/' /home/user/cdj-850-emulator/scripts/dsp/master_tempo/main_cpu/sh2sim.c > sim.c; gcc -O2 $PF -o sim sim.c 2>/dev/null
C="sh-elf-gcc -m2a-nofpu -mb"; $C -O2 -fwrapv -ffreestanding -w "$@" -DSTATE -c -o p.o engine.c 2>&1 | grep -i error
(echo '#include "engine.c"'; echo 'S SS;') > st.c; $C -O1 -w -Dplanned_init=xi -Dplanned_push=xp -Dplanned_pull=xq -c -o s.o st.c
sh-elf-gcc -m2a -nostartfiles -Wl,--no-warn-mismatch,-Ttext=0x0DE00000,-e,_planned_init -o p.elf p.o s.o -lc -lgcc 2>&1 | grep -i "error\|undefined"; sh-elf-objcopy -R .stack -R .eh_frame -O binary p.elf p.bin
a() { sh-elf-nm p.elf | awk -v s=_$1 '$3==s{print $1}'; }
for f in ${FILL:-24 48}; do echo "$d $r fill $f: $(./sim p.bin $(a planned_init) $(a planned_push) $(a planned_pull) $(a SS) $(awk "BEGIN{printf \"%.0f\",($r-1)*65536}") $t o.raw $h $f 2>prof.txt)"; tail -2 prof.txt | cut -c1-200; done
