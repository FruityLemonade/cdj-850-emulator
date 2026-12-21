# DSP56371 bench tools

Tools for studying the CDJ DSP programs outside QEMU. They need your own
firmware extracts (`scripts/firmware/prepare_firmware.sh`); no firmware is
stored here.

- `extract_segments.py {cdj850|cdj400} <main_unpacked.bin> <outdir>` writes the
  four SHI boot segments.
- `dis563.py <segN.be24> [start] [end]` disassembles DSP56300 code. It reads its
  opcode patterns from `optable.txt`, generated from the dsp56300 project's
  `opcodeinfo.h` (not stored here):

  ```bash
  git clone --depth 1 https://github.com/dsp56300/dsp56300.git /tmp/dsp56300
  grep -o -E 'OpcodeInfo\([A-Za-z0-9_]+,\s*"[^"]+",\s*"[^"]+"' /tmp/dsp56300/source/dsp56kEmu/opcodeinfo.h \
    | sed -E 's/OpcodeInfo\(([A-Za-z0-9_]+),\s*"([^"]+)",\s*"([^"]+)"/\1|\2|\3/' > scripts/dsp/optable.txt
  ```

  Operand decoding covers the common forms; unusual ones print their raw fields.
- `build_fx.sh <builddir>` builds `fx`, the emulator's DSP core
  (`hw/cdj/common/dsp56300.c`) run standalone:

  ```
  fx seg1 seg2 seg3 seg4 <word0 low16 hex> <word0 top8 hex> <seconds> <out.raw> [850]
  ```

  It boots the four `.frame` files over SHI, sends the 6-byte runtime command
  (word 1 = `0x080000`, 1x) every 512 slots and writes the ESAI output as raw
  44.1 kHz stereo s16le. With `850` it feeds input the way CDJ-850 MAIN does
  (one 90-word block per DSPDREQ edge: `0,0,0,0xCE5C/0xCA5A,84 samples,0,0`);
  otherwise like the CDJ-400 FPGA. The source is a 1 kHz sine, or a beat with
  `FX_SRC=1`; `FX_RAMP=1` sweeps the depth byte 0 → 0xFF → 0 after 1 s. Set
  `CDJ850_DSP_IPS=1024` or more: effects starve the DSP at 384.
  `FX_GATE_MS=<ms>` toggles word-0 bit 14 every `<ms>` (the CDJ-400 TRANS gate:
  use word 0 `0800`, top `d2`, 48 ms). `FX_CMD_SLOTS=<n>` sends the command every
  `<n>` slots instead of 512, for finer timing.
  `FX_GATE_BEAT_MS=<ms>` with `FX_GATE_DIV=<n>` locks the gate to the fed
  position instead: n slices per beat, the second half of each muted, beat 0 at
  source sample 0 (with `FX_SRC=1` the kicks fall every 500 ms). `FX_GATE_LOG=1`
  prints each toggle with the output and fed sample counts.
  `FX_W0_SEQ=<hex,hex,...>` sends these words
  as word 0's low half in turn, one per command (from `FX_W0_SEQ_FROM=<s>` on, 0
  before it), for a mod that spreads a value over several commands.
  `FX_SRC=2` feeds white noise (for repeat and delay checks). `FX_LOOP_MS=<ms>`
  replays the `<ms>` of source after 1 s forever, as CDJ-400 MAIN feeds a ROLL
  loop. `FX_DUMP_Y=<addr>:<count>` (hex) prints Y memory after the run, for
  example `b8:4`, the effect handler table.
  `FX_XLOG=<file>:<s>` logs X:$04 (read pointer), X:$1D, X:$29, X:$2A, X:$1E and
  X:$1F for each output frame over 0.2 s from `<s>`. `FX_TRACE_M=1` prints the
  values each M register took. For ROLL use `FX_CMD_SLOTS=882`, the 10 ms MAIN
  cadence: each command restarts the DSP's speed ramp.
  `FX_FEED_FAST=1` feeds the CDJ-400 path on DSPDREQ alone, as the FPGA does,
  instead of holding input to real time: ROLL needs about rate x real-time input.
  With `850` the DSP's own receive clock paces the block (6.4 words per output
  slot); `FX_FEED_LAT=<slots>` (11.3 us each) adds MAIN's delay before each block.
  `FX_W1=<hex>` sets SHI word 1 (default `080000`). The harness ops use the
  boards' effect slot budget (`fx_slot_budget = 2048`); `CDJ_DSP_FX_IPS=0` turns
  it off.
