#!/bin/bash
# run.sh segdir speed% in out secs
W=$(/tmp/v/bin/python -c "print('%06x'%(0x400000|round(0x80000*(1+$2/100))))")
P=$1/cdj850_seg
FX_CMD_SLOTS=882 FX_JLOG=$4.j FX_W1=$W FX_WAV=$3 /tmp/w/fxw ${P}1.frame ${P}2.frame ${P}3.frame ${P}4.frame 0000 e2 $5 $4 850
