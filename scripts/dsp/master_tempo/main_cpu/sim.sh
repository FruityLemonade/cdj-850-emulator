#!/bin/sh
# sim.sh <speed> <in.raw> <out.raw> <hops> [line fill]: builds planned.c for SH-2A (gcc-sh-elf) and runs it in sh2sim
set -e
D=${B:-/tmp/slim/sh}; mkdir -p $D
printf 'static Planned S;\n' > $D/state.c
sh-elf-gcc -m2a-nofpu -mb -O2 -fwrapv -ffreestanding -fno-builtin-memcpy ${XF:-} -c -o $D/p.o planned.c
printf '#include "planned.h"\nPlanned S;\n' | sh-elf-gcc -m2a-nofpu -mb -I. -x c -c -o $D/s.o -
sh-elf-gcc -m2a -nostartfiles -Wl,--no-warn-mismatch,-Ttext=0x0DE00000,-e,_planned_init -o $D/p.elf $D/p.o $D/s.o -lc -lgcc 2>$D/ld.log || { head $D/ld.log; exit 1; }
sh-elf-objcopy -R .stack -R .eh_frame -O binary $D/p.elf $D/p.bin
a() { sh-elf-nm $D/p.elf | awk -v s=_$1 '$3==s{print $1}'; }
[ -x $D/sh2sim ] && [ $D/sh2sim -nt sh2sim.c ] || gcc -O2 -fwrapv -o $D/sh2sim sh2sim.c
$D/sh2sim $D/p.bin $(a planned_init) $(a planned_push) $(a planned_pull) $(a S) $(awk "BEGIN{printf \"%.0f\",($1-1)*65536}") "$2" "$3" $4 ${5:-48}
