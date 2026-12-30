# Contributing to the emulator

Bug reports, fixes, and new findings about the players are all welcome. This page covers where things go and what a pull request needs. To get the emulator running first, follow the [quick start](README.md#quick-start).

## Is this the right repository?

| Your change is about | Repository |
|---|---|
| The emulator, and notes on how the players' hardware works | This one |
| CDJ-850 mods and the CDJ-850 patcher site | [cdj-850-mods](https://github.com/FruityLemonade/cdj-850-mods) |
| CDJ-350 mods and the CDJ-350 patcher site | [cdj-350-mods](https://github.com/FruityLemonade/cdj-350-mods) |
| The computer app that plays a library over USB-B | [USBdjLink](https://github.com/FruityLemonade/USBdjLink) |

If a mod needs a change in the emulator, open one pull request in each repository and link them.

## Report a problem

[Open an issue](https://github.com/FruityLemonade/cdj-850-emulator/issues/new) with:

- what happened, what you expected, and the steps to make it happen again
- your system (Windows, Linux or macOS) and processor
- which player you ran, the full command, and any mods you had on
- the lines around the error. For a failed build, look in `logs/`

## Set up

You need Python 3.11 or newer. The unit tests run without firmware and without building QEMU:

```sh
git clone https://github.com/FruityLemonade/cdj-850-emulator.git
cd cdj-850-emulator
python3 -m pip install -r requirements-dev.txt
python3 -m pytest tests
```

The live tests skip until `./setup.sh` has built QEMU and unpacked your own firmware file. If you change the emulated hardware, please run them too. Tests that need the mods look for a cdj-850-mods checkout at `../cdj-850-mods` or in `CDJ_MODS`.

## Where things go

| Path | What's in it |
|---|---|
| `hw/cdj/` | The emulated boards, in C: `common/` for shared parts, `boards/` for each player |
| `patches/` | Our changes to QEMU itself |
| `launcher/` | What `setup.sh` and `start.sh` do |
| `app/` | The virtual deck window |
| `midi/` | The MIDI controller bridge |
| `models/` | One profile per player |
| `scripts/` | Build, firmware, USB stick, Ghidra and test tools |
| `tests/` | The tests |
| `docs/` | Guides, firmware notes and service manual digests |

## Change the emulator

- **Board code:** edit it in `hw/cdj/`, never in `qemu-src/`. Every build copies it over. `./build.sh display` rebuilds the CDJ-850 and CDJ-350 emulator, and `./build.sh source m68k` the CDJ-400's (see the [README](README.md#cdj-400-experimental)).
- **QEMU itself:** edit it in `qemu-src/`, then run `./patches/regen.sh` and commit the changed files in `patches/`. If you change a QEMU file that has no patch yet, add it to the `FILES` list in that script first.
- **Hardware facts:** check the service manual digests in `docs/` before working something out again. If you guess, say so in a comment.
- **Firmware findings:** when you work out what a function or address does, add it to that player's annotation file in `scripts/ghidra/` and to its notes: [CDJ-350](docs/cdj350.md), [CDJ-400](docs/cdj400.md), or the [CDJ-850 modding reference](https://github.com/FruityLemonade/cdj-850-mods/blob/main/docs/cdj850-modding.md) in the mods repository.

`launcher/`, `models/` and `scripts/firmware/` are also copied into both mods repositories, and the CDJ-850 one picks up changes from `main` every hour. Take extra care there, because a mistake can reach the patcher site.

## Rules

- **Never commit anything from Pioneer:** no firmware, flash images, fonts, artwork, manuals or schematics. That includes firmware bytes in annotations and snapshots. Don't attach them to issues either.
- **Say how you know something.** Seen in a trace, read in the service manual, measured on a real deck and guessed are four different things.
- **Trust the code over the docs.** If you find a page that is wrong, fix it in the same pull request.
- **Start new source files** with an `SPDX-License-Identifier: GPL-2.0-or-later` comment, like the others.

## Open a pull request

Branch from `main` and keep each pull request to one topic. Two small ones are easier to review than one large one. Before you open it, run the tests, and if you changed a script, the same checks GitHub runs:

```sh
python3 -m pytest tests
python3 -m compileall -q app launcher midi scripts tests
git ls-files -z '*.sh' | xargs -0 shellcheck --shell=bash --severity=warning \
  --exclude=SC2034,SC2155,SC1072,SC1073
```

In the description, say:

- what changes, and for which players
- how you tested it: unit tests, live tests, or against a real deck
- what is still open

The owner reviews and merges.

By contributing, you agree that your work is released under this project's license, [GPL-2.0-or-later](LICENSE).
