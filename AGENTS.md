# Project Instructions

## Subagent routing

For project tasks that use subagents or orchestrator mode, route data-gathering agents to the hydrogen light model, and analysis and judgement-calls to hydrogen medium or high. Reserve the neon model for complex multi-step reasoning. The orchestrator coordinates the work and verifies the result.

## CDJ-850 Reference & Reverse Engineering

When working on CDJ-850 hardware, firmware, or emulator behavior, consult the service manual digest alongside PyGhidra (`pyghidra-mcp`) and SCIF1 captures:

- **Service manual agent reference:** `docs/cdj850-service-manual.md`, a structured digest of the Pioneer CDJ-850 service manual (`f70e4d.pdf`, RRV4128), and `docs/cdj850-modding.md` in the [cdj-850-mods repo](https://github.com/FruityLemonade/cdj-850-mods) (the firmware mods live there, not here) for reverse-engineered firmware internals and modding hooks.
- Check `docs/cdj850-service-manual.md` before guessing or re-deriving IC/board mappings, MAIN CPU (`IC103`, SH7263) and Panel CPU (`IC1007`) pin/net maps, user settings in flash, boot/power-on sequence, error codes, service modes, firmware update/recovery, USB switching, signal levels, waveforms/timing, power rails, or PDF page references.

## CDJ-350

The CDJ-350 shares the CDJ-850's MAIN board; `docs/cdj350.md` covers the firmware and the `cdj350` machine, and `docs/cdj350-service-manual.md` digests its service manual (RRV4069). Check both before re-deriving CDJ-350 hardware or panel-link facts.

## CDJ-400

Consult `docs/cdj400.md`, the service manual digest `docs/cdj400-service-manual.md` (RRV3679), and the dedicated `pyghidra-mcp-cdj400` project when investigating CDJ-400 hardware, firmware, or emulator behavior. Its imported programs are `flash_cdj400.bin` at `0x00000000` and `main_unpacked.bin` at `0x31000000`.

## CDJ-850 Memory and Cache Analysis

Use the SH7263 cache hit/miss profiler and coherency checker whenever investigating CDJ-850 MAIN CPU memory. Follow `docs/cdj850-cache-model.md` to run the relevant workload with `scripts/cache/cache_run.py` and review the coherency report and per-PC profile. Use `scripts/ghidra/apply_cache_profile.py` to correlate the profile with Ghidra functions when needed. Check the report for model warnings before drawing conclusions.

## Keep tool output focused

Filter firmware traces and logs before returning them to the chat. Start with counts, warnings, and short excerpts around the relevant timestamp, address, or event. For SCIF1 captures and cache reports, include enough surrounding records to establish event order or explain a warning. Keep the full output available locally and widen the excerpt when the evidence warrants it.

## Keep the Ghidra annotations up to date (Claude, Codex, Antigravity)

Whenever you discover or confirm a function, RAM or flash address, pool word, task, hook point, or behaviour in Ghidra, the emulator, a trace, mod work, or a doc, update the matching program’s `functions`, `labels`, or `comments` in the player’s shared annotation bundle in the same change.

| Player | Annotation bundle | Keep consistent with |
| --- | --- | --- |
| CDJ-850 | `scripts/ghidra/cdj850-annotations.json` | `docs/cdj850-modding.md` and `mods/payload/include/c850.h` in the cdj-850-mods repo (`CDJ_MODS`, or `../cdj-850-mods`) |
| CDJ-350 | `scripts/ghidra/cdj350-annotations.json` | `docs/cdj350.md` |
| CDJ-400 | `scripts/ghidra/cdj400-annotations.json` | `docs/cdj400.md` |

Place comments at addresses inside the imported image. Labels may name RAM addresses. Validate the JSON and keep firmware bytes out of the bundle.

## Firmware mods live in a separate repo

The CDJ-850 and CDJ-350 mods, their tests, the SH toolchain script and the modding docs are in [cdj-850-mods](https://github.com/FruityLemonade/cdj-850-mods), not here. The emulator finds a checkout through `$CDJ_MODS`, else a sibling `../cdj-850-mods` (`launcher/layout.py: find_mods`); without one it sets up, starts and runs stock firmware, and the mod features say a checkout is needed. Tests that need the mods skip with "(needs CDJ_MODS)". The mods repo's live tests use `CDJ_EMULATOR=<this checkout>`.
