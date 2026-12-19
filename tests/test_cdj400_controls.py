# SPDX-License-Identifier: GPL-2.0-or-later
"""CDJ-400 secondary controls, end to end on a live board.

One boot plays the tone stick (440 Hz / 660 Hz MP3, autoplays from USB) and
drives the panel over CDJ_PANEL_KEYSOCK. Each control is checked three ways
where the firmware allows: its RAM state (QEMU monitor `xp`), the 114-byte
panel TX frame (lamps, VFD text and time digits), and, for the jog effects,
the command word the MAIN CPU sends the DSP56371 over SHI (CDJ400_SHI_LOG).

Time: every wait and measurement is in guest time (QEMU_CLOCK_VIRTUAL), so a
loaded host cannot fail a timing assertion. QEMU runs with -icount, which
derives the virtual clock from executed instructions rather than the host
clock. Panel frames are stamped with the guest time they were sent at (the
"clk <ms>" datagram CDJ_PANEL_STATECLK adds before each "pnl") and the clock is
polled through a read-only emulator register of the FPGA (VCLOCK). Wall-clock
timeouts only bound how long a wait may take before it gives up.

Inputs are stamped too. Each read of the clock is a monitor round trip (about
45 ms of wall time, 0.2 s of guest time between polls on a 4-vCPU host), far
too coarse for a platter pumped every 10 ms or for a hold that must still be
down when it is measured. So Deck.schedule() stops the VM, reads the clock,
sends key lines stamped "@<guest_ms>" and resumes: the FPGA model queues them
and applies each at its guest time, with its duration counted from the stamp
(hw/cdj/boards/cdj400/fpga.c). The deck app sends unstamped lines, which
still take effect when they arrive.

Media: extract/cdj400/tonestick.img, or CDJ400_TONE_STICK.
"""
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time

import pytest

ROOT = Path(__file__).resolve().parents[1]
BUILD = Path(os.environ.get("QEMU_M68K_BUILD", ROOT / "qemu-build-m68k"))
QEMU = BUILD / ("qemu-system-m68k.exe" if os.name == "nt" else "qemu-system-m68k")
FLASH = ROOT / "extract/cdj400/flash_cdj400.bin"
MAIN = ROOT / "extract/cdj400/main_unpacked.bin"
STICK = Path(os.environ.get("CDJ400_TONE_STICK", ROOT / "extract/cdj400/tonestick.img"))

# RX packet byte, mask (app/faces/cdj400/face.json)
REV = (0x0E, 0x80)
LOOP_DIV_L, LOOP_DIV_R, RELOOP = (0x0E, 0x01), (0x0E, 0x02), (0x0E, 0x04)
TIME, TEXT = (0x12, 0x20), (0x12, 0x10)
JET, ROLL, WAH, HOLD = (0x12, 0x08), (0x12, 0x04), (0x12, 0x02), (0x12, 0x01)
VINYL = (0x10, 0x04)
PUSH = (0x0C, 0x01)
PLAY, TRACK_PREV = (0x0E, 0x20), (0x0F, 0x04)
LOOP_OUT = (0x0E, 0x08)
MEMORY, CALL = (0x11, 0x02), (0x11, 0x01)
TRACK_NEXT, BACK = (0x0F, 0x08), (0x11, 0x08)
CUE, LOOP_IN = (0x0E, 0x40), (0x0E, 0x10)
SEARCH_FWD, SEARCH_REV = (0x0F, 0x10), (0x0F, 0x20)
USB, DISC = (0x0F, 0x01), (0x0F, 0x02)
TEMPO_RANGE, MASTER_TEMPO = (0x10, 0x02), (0x10, 0x01)

# Emulator-only FPGA register: QEMU_CLOCK_VIRTUAL in ms (hw/cdj/boards/cdj400/fpga.c)
VCLOCK = 0xC0000100
# Guest time follows executed instructions, not the host clock. 2^3 ns an
# instruction is about a 125 MHz ColdFire; sleep=off lets idle guest time run
# ahead of the wall clock so a quiet host finishes sooner.
ICOUNT = "shift=3,align=off,sleep=off"
# Wall-clock seconds a guest-time wait may take before it gives up
WALL_PER_GUEST_S = 60

# Firmware RAM (main_unpacked.bin, see scripts/ghidra/cdj400-annotations.json)
DIRECTION_REV = 0x311155E6
UTILITY_MODE = 0x311155F0
AUTO_CUE = 0x31115642
TIME_REMAIN = 0x31115660
LOOP_ACTIVE = 0x311155E9
EFFECT_SELECT = 0x311155F6
EFFECT_ACTIVE = 0x311155FA
EFFECT_HOLD = 0x311155FF
EFFECT_SET_VINYL = 0x311155EE
BPM_X10 = 0x3111889A
MEMORY_PENDING = 0x31115635
OUT_ADJUST = 0x311155F9
ADJUST_FRAME = 0x31EDCB5C
SOURCE_USB = 0x311155E8
LOOP_IN_SET = 0x311155F1
TEMPO_RANGE_X = 0x3111569A      # 300 = 6 %, 200 = 10 %, 320 = 16 %
TEMPO_WIDE = 0x31115614
RANGE_BADGE = {0x02: "6", 0x04: "10", 0x08: "16", 0x40: "WIDE"}   # tx[102]


def _beat_loop_s(bpm_x10):
    """FUN_3103c030: 4 beats = 0x4650 (18000) / BPM CD frames at 75/s,
    BPM rounded from the x10 word, 130 when there is none."""
    bpm = (bpm_x10 + 5) // 10 if bpm_x10 else 130
    return (18000 // bpm) / 75

_SEG = {"a": 0x01, "b": 0x02, "f": 0x04, "g": 0x08, "c": 0x10, "e": 0x20, "d": 0x40}
_DIGITS = {sum(_SEG[s] for s in segs): ch for ch, segs in {
    "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd",
    "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg", "-": "g", " ": ""}.items()}


def _port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _font():
    """Glyph -> character, from the firmware's 5x7 font (6 bytes a char)."""
    fw, base, m35 = MAIN.read_bytes(), 0x3106580C - 0x31000000, (1 << 35) - 1
    font = {}
    for c in range(0x20, 0x7F):
        g = int.from_bytes(fw[base + 6 * c:base + 6 * c + 6], "little") & m35
        font.setdefault(g, chr(c))
    font[0] = " "
    return font


class Deck:
    def __init__(self, tmp):
        self.kp, sp, mp = _port(), _port(), _port()
        self.state = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.state.bind(("127.0.0.1", sp))
        self.state.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 << 20)
        self.state.setblocking(False)
        self.keys = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.log = tmp / "qemu.log"
        env = dict(os.environ, CDJ_PANEL_KEYSOCK=str(self.kp), CDJ_PANEL_STATESOCK=str(sp),
                   CDJ400_SHI_LOG="1",
                   CDJ_PANEL_STATECLK="1")
        env.pop("CDJ_DSP_AUDIO", None)
        args = [str(QEMU), "-M", "cdj400", "-display", "none", "-serial", "none",
                "-icount", ICOUNT,
                "-monitor", f"tcp:127.0.0.1:{mp},server,nowait",
                "-drive", f"if=pflash,format=raw,file={FLASH},snapshot=on",
                "-drive", f"if=none,id=usbstk,file={STICK},format=raw,snapshot=on",
                "-device", "usb-storage,drive=usbstk,port=1"]
        self.proc = subprocess.Popen(args, env=env, stdout=subprocess.DEVNULL,
                                     stderr=open(self.log, "w"))
        self.frames = []                # (guest seconds, 114-byte frame)
        self.clk = 0.0
        for _ in range(50):
            try:
                self.mon = socket.create_connection(("127.0.0.1", mp))
                break
            except OSError:
                time.sleep(0.1)
        self.mon.settimeout(60)
        self._prompt()
        self.font = _font()

    def pump(self):
        """Take in every state datagram that has arrived: the "clk <ms>" before
        a frame stamps it with the guest time it was sent at."""
        while True:
            try:
                msg = self.state.recv(1024).decode()
            except (BlockingIOError, OSError):
                return
            if msg.startswith("clk "):
                self.clk = int(msg[4:]) / 1000
            elif msg.startswith("pnl "):
                self.frames.append((self.clk, bytes.fromhex(msg[4:])))

    def vnow(self):
        """Guest time in seconds, read from the emulator's clock register."""
        self.pump()
        self.mon.sendall(f"xp /1wx {VCLOCK:#x}\n".encode())
        out = self._prompt()
        m = re.search(r"%x:\s+(0x[0-9a-f]+)" % VCLOCK, out)
        assert m, out
        self.pump()
        return int(m.group(1), 16) / 1000

    def vsleep(self, secs):
        """Sleep `secs` of guest time. The wall clock only bounds the wait."""
        end, give_up = self.vnow() + secs, time.monotonic() + WALL_PER_GUEST_S * max(secs, 1)
        while self.vnow() < end:
            assert time.monotonic() < give_up, "guest clock stalled"
            time.sleep(0.02)

    def vsleep_until(self, t):
        """Sleep until guest time `t` (seconds)."""
        now = self.vnow()
        give_up = time.monotonic() + WALL_PER_GUEST_S * max(t - now, 1)
        while now < t:
            assert time.monotonic() < give_up, "guest clock stalled"
            time.sleep(0.02)
            now = self.vnow()

    def _cmd(self, cmd):
        self.mon.sendall(f"{cmd}\n".encode())
        return self._prompt()

    def schedule(self, events, lead=0.02):
        """Send key lines to take effect at exact guest times: `events` is
        [(offset_s, datagram)], offsets from the returned guest time t0. The
        VM (and with -icount its clock) is stopped while they go out, so none
        can arrive late."""
        self._cmd("stop")
        try:
            t0 = self.vnow() + lead
            batch = ""
            for off, line in events:
                entry = f"@{round((t0 + off) * 1000)} {line}\n"
                if len(batch) + len(entry) > 1400:
                    self.keys.sendto(batch.encode(), ("127.0.0.1", self.kp))
                    batch = ""
                batch += entry
            if batch:
                self.keys.sendto(batch.encode(), ("127.0.0.1", self.kp))
        finally:
            self._cmd("cont")
        return t0

    def _prompt(self):
        buf, end = b"", time.monotonic() + 60
        while not buf.endswith(b"(qemu) ") and time.monotonic() < end:
            try:
                buf += self.mon.recv(65536)
            except socket.timeout:
                break
        return buf.decode(errors="replace")

    def rd(self, addr, size="b"):
        self.pump()
        self.mon.sendall(f"xp /1{size}x {addr:#x}\n".encode())
        out = self._prompt()
        self.pump()
        m = re.search(r"%x:\s+(0x[0-9a-f]+)" % addr, out)
        return int(m.group(1), 16) if m else None

    def press(self, key, ms=200, settle=1.0):
        t0 = self.schedule([(0, f"{key[0]:#04x}:{key[1]}:{ms}:or")])
        self.vsleep_until(t0 + ms / 1000 + settle)

    def send(self, datagram):
        self.keys.sendto(datagram.encode(), ("127.0.0.1", self.kp))

    def last(self):
        self.pump()
        return self.frames[-1][1]

    def text(self, f=None):
        f = f or self.last()
        out = ""
        for cell in range(12):
            g, odd = divmod(cell, 2)
            base = 18 * g + 6 * odd
            out += self.font.get(int.from_bytes(f[base:base + 5], "little") & ((1 << 35) - 1), "?")
        return out

    @staticmethod
    def seconds(f):
        """The time display (mm:ss.ff, ff in 1/75 s), or None while blank."""
        try:
            ch = [_DIGITS[f[i] & 0x7F] for i in (31, 30, 51, 50, 49, 48)]
            return int(ch[0] + ch[1]) * 60 + int(ch[2] + ch[3]) + int(ch[4] + ch[5]) / 75
        except (KeyError, ValueError):
            return None

    def times(self, secs):
        t0 = self.vnow()
        self.vsleep(secs)
        return self.times_between(t0, float("inf"))

    def times_between(self, a, b):
        """The time display of the frames sent in guest time [a, b)."""
        self.pump()
        return [s for s in (self.seconds(f) for t, f in self.frames if a <= t < b) if s is not None]

    def mid_track(self, elapsed=4.0, left=12.0, timeout=60.0):
        """Wait for a play position the firmware's loop and reverse guards
        accept: some seconds into a track (LOOP IN and the beat loop need
        ring history behind the playhead) and well before its end. The tone
        stick's tracks are short, so near an end, or once the last one has
        stopped, TRACK - restarts the track and PLAY resumes it."""
        track, since = None, self.vnow()
        end = time.monotonic() + WALL_PER_GUEST_S * timeout
        while time.monotonic() < end:
            f = self.last()
            remain = self.seconds(f)
            if not f[105] & 0x10 or (remain is not None and remain < left):
                self.press(TRACK_PREV, settle=1.5)
                if not self.last()[105] & 0x10:
                    self.press(PLAY, settle=1.0)
                track = None
                continue
            if f[12:15] != track:
                track, since = f[12:15], self.vnow()
            remain = self.seconds(f)
            if remain is not None and remain > left and self.vnow() - since >= elapsed:
                return
            self.vsleep(0.2)
        raise AssertionError("no mid-track position within %.0f s" % timeout)

    def shi_cmds(self):
        return re.findall(r"cdj400\.dsp_shi: cmd ([0-9a-f]{6}) ", self.log.read_text())

    def late_keys(self):
        return re.findall(r"cdj400\.fpga: stamped key .*", self.log.read_text())

    def close(self):
        try:
            self.mon.sendall(b"quit\n")
            self.proc.wait(5)
        except (OSError, subprocess.TimeoutExpired):
            self.proc.kill()


def _wraps(ts):
    return [round(b - a, 2) for a, b in zip(ts, ts[1:]) if b - a > 0.3]


@pytest.fixture(scope="module")
def deck(tmp_path_factory):
    if not (QEMU.is_file() and FLASH.is_file() and MAIN.is_file() and STICK.is_file()):
        pytest.skip("qemu-system-m68k, the CDJ-400 firmware or the tone stick is missing")
    d = Deck(tmp_path_factory.mktemp("cdj400ctl"))
    deadline = time.monotonic() + WALL_PER_GUEST_S * 40
    while time.monotonic() < deadline:          # boot, mount, autoplay
        d.pump()
        if d.frames and d.last()[105] & 0x10 and d.seconds(d.last()):
            break
        time.sleep(0.2)
    else:
        d.close()
        pytest.fail("the tone stick did not autoplay")
    d.vsleep(1)
    yield d
    late = d.late_keys()
    d.close()
    assert not late, late


def test_direction_rev(deck):
    """REV plays backwards: the REMAIN time counts up, lamp tx[105] 0x04."""
    assert deck.rd(TIME_REMAIN) == 1
    deck.mid_track()
    deck.press(REV)
    ts = deck.times(2.5)
    assert deck.rd(DIRECTION_REV) == 1 and deck.last()[105] & 0x04
    assert ts[-1] - ts[0] > 1.5, ts
    deck.press(REV)
    ts = deck.times(2.5)
    assert deck.rd(DIRECTION_REV) == 0 and not deck.last()[105] & 0x04
    assert ts[0] - ts[-1] > 1.5, ts


def test_time_mode_and_auto_cue(deck):
    deck.press(TIME)                              # short: elapsed / remain
    assert deck.rd(TIME_REMAIN) == 0 and not deck.last()[34] & 0x40
    deck.press(TIME)
    assert deck.rd(TIME_REMAIN) == 1 and deck.last()[34] & 0x40
    deck.press(TIME, ms=2000)                     # >= 1 s: AUTO CUE
    assert deck.rd(AUTO_CUE) == 1 and deck.last()[88] & 0x40
    deck.press(TIME, ms=2000)
    assert deck.rd(AUTO_CUE) == 0 and not deck.last()[88] & 0x40


def test_utility_mode(deck):
    deck.press(TEXT, ms=2000)                     # >= 1 s: UTILITY
    assert deck.rd(UTILITY_MODE) == 2
    assert "JOG ILLUMI" in deck.text()
    seen = []
    for _ in range(2):
        deck.send("0x02:1:0:rot")
        deck.vsleep(0.8)
        seen.append(deck.text())
    assert any("MIDI CH" in s for s in seen) and any("A.CUE LEVEL" in s for s in seen), seen
    deck.press(PUSH)                              # edit the auto-cue level
    assert deck.rd(UTILITY_MODE) == 3 and "dB" in deck.text()
    for _ in range(3):                            # commit, back to play mode
        deck.press(PUSH, settle=1.5)
        if deck.rd(UTILITY_MODE) == 1:
            break
    assert deck.rd(UTILITY_MODE) == 1


@pytest.mark.parametrize("key", [LOOP_DIV_L, LOOP_DIV_R], ids=["divide-", "divide+"])
def test_loop_divide_beat_loop_and_reloop(deck, key):
    """With no loop, LOOP DIVIDE -/+ both start a 4-beat loop of 18000/BPM
    CD frames (FUN_3103c030; 130 BPM with no grid -> 138 frames, 1.84 s).
    RELOOP/EXIT leaves it, and a second RELOOP returns to it (hot loop)."""
    assert deck.rd(LOOP_ACTIVE) == 0
    deck.mid_track(left=16.0)
    deck.press(key, settle=0.3)
    wraps = _wraps(deck.times(4.5))
    want = _beat_loop_s(deck.rd(BPM_X10, "h"))
    assert deck.rd(LOOP_ACTIVE) == 1
    assert len(wraps) >= 2 and all(abs(w - want) < 0.05 for w in wraps), (want, wraps)
    deck.press(RELOOP)
    assert deck.rd(LOOP_ACTIVE) == 0 and not _wraps(deck.times(2.5))
    deck.press(RELOOP, settle=0.3)
    wraps = _wraps(deck.times(4.5))
    assert deck.rd(LOOP_ACTIVE) == 1 and wraps and all(abs(w - want) < 0.05 for w in wraps), wraps
    deck.press(RELOOP)
    assert deck.rd(LOOP_ACTIVE) == 0


def test_memory_and_call(deck):
    """MEMORY stores the playing loop, CALL brings it back. With a USB
    source the store ends in a WRITE(10) of the cue file to the stick, and
    the deck froze there until the TD242LP model stopped raising OUT buffer
    requests the firmware has no data left to answer (td242lp_out_withdraw)."""
    deck.mid_track(left=18.0)
    deck.press(LOOP_DIV_L, settle=0.5)
    want = _beat_loop_s(deck.rd(BPM_X10, "h"))
    assert deck.rd(LOOP_ACTIVE) == 1
    deck.press(MEMORY, ms=300, settle=0.3)
    assert "MEMORY" in deck.text()
    n = len(deck.frames)
    deck.vsleep(3.5)
    assert len(deck.frames) - n > 50, "panel frames stopped after MEMORY"
    assert deck.rd(MEMORY_PENDING) == 0 and "MEMORY" not in deck.text()
    deck.press(RELOOP)
    assert deck.rd(LOOP_ACTIVE) == 0
    deck.press(CALL, ms=300, settle=0.3)
    assert "CALL" in deck.text() and deck.rd(LOOP_ACTIVE) == 1
    ts = deck.times(1.5)                          # cued, paused at loop in
    assert ts and max(ts) - min(ts) < 0.05, ts
    deck.press(PLAY, settle=0.3)
    wraps = _wraps(deck.times(4.5))
    assert len(wraps) >= 2 and all(abs(w - want) < 0.05 for w in wraps), (want, wraps)
    deck.press(RELOOP)
    assert deck.rd(LOOP_ACTIVE) == 0


def test_out_adjust(deck):
    """LOOP OUT inside a loop enters OUT ADJUST (FUN_31043af8); the platter
    moves the loop-out frame (FUN_3103f468 -> FUN_310714b4) and a second LOOP
    OUT leaves the mode with the loop that much longer."""
    deck.mid_track(left=16.0)
    deck.press(LOOP_DIV_L, settle=0.5)
    want = _beat_loop_s(deck.rd(BPM_X10, "h"))
    deck.press(LOOP_OUT, settle=0.5)
    assert deck.rd(LOOP_ACTIVE) == 1 and deck.rd(OUT_ADJUST) == 1
    f0 = deck.rd(ADJUST_FRAME, "w")
    _jog(deck, 60, 1.0, touch=False)
    deck.vsleep(0.4)
    f1 = deck.rd(ADJUST_FRAME, "w")
    assert 10 < f1 - f0 < 75, (f0, f1)
    deck.press(LOOP_OUT, settle=0.3)
    assert deck.rd(OUT_ADJUST) == 0 and deck.rd(LOOP_ACTIVE) == 1
    longer = want + (f1 - f0) / 75
    wraps = _wraps(deck.times(4.5))
    assert wraps and all(abs(w - longer) < 0.06 for w in wraps), (longer, wraps)
    deck.press(RELOOP)
    assert deck.rd(LOOP_ACTIVE) == 0


def _jog(deck, degrees_s, secs, touch, step=0.01):
    """Turn the platter at `degrees_s` for `secs` of guest time. The app's
    own Jog is pumped by hand (no thread) every `step` of guest time, and
    what it sends goes out as one stamped schedule, so the platter turns
    as smoothly as it does from the app, however coarsely the test can read
    the guest clock. Returns the guest time the hand lets go."""
    sys.path.insert(0, str(ROOT / "app"))
    from controls import Jog  # noqa: E402
    face = json.loads((ROOT / "app/faces/cdj400/face.json").read_text())
    events, now = [], 0.0
    jog = Jog(lambda line: events.append((now, line)), **face["jog"]["counter"])
    if touch:
        jog.touch(True)
    for k in range(1, round(secs / step) + 1):
        now = k * step
        jog.turn(degrees_s * step, now)
    jog.touch(False)
    jog.release(now)
    t0 = deck.schedule(events)
    deck.vsleep_until(t0 + secs)
    return t0 + secs


@pytest.mark.parametrize("vinyl, key, select, name, lamp, fx_bit", [
    (True, JET, 0, "BUBBLE", 0x80, None),
    (True, WAH, 1, "WAH", 0x20, 0x200),
    (True, ROLL, 2, "TRANS", 0x40, None),
    (False, JET, 0, "JET", 0x80, 0x100),
    (False, WAH, 1, "WAH", 0x20, 0x200),
    (False, ROLL, 2, "ROLL", 0x40, None),
], ids=["bubble", "wah-vinyl", "trans", "jet", "wah", "roll"])
def test_jog_effects(deck, vinyl, key, select, name, lamp, fx_bit):
    """JET/BUBBLE, WAH, ROLL/TRANS (FUN_31022fc4): VINYL mode picks
    BUBBLE/TRANS, CDJ mode JET/ROLL. The lamp blinks; touching the platter
    and turning it raises the effect depth in the DSP command word."""
    if bool(deck.rd(EFFECT_SET_VINYL)) != vinyl:
        deck.press(VINYL)
    assert bool(deck.rd(EFFECT_SET_VINYL)) == vinyl
    n0 = len(deck.shi_cmds())
    deck.press(key, settle=0.3)
    assert deck.rd(EFFECT_ACTIVE) == 1 and deck.rd(EFFECT_SELECT) == select
    assert name in deck.text()
    t0 = deck.vnow()
    _jog(deck, 300, 2.0, touch=True)
    assert any(f[104] & lamp for t, f in deck.frames if t >= t0)
    if fx_bit:
        words = [int(c, 16) & 0xFFFF for c in deck.shi_cmds()[n0:]]
        # bits 0x300 the effect, 0x1000 the sign, low byte the depth
        mine = [w & 0xFF for w in words if w & 0x0300 == fx_bit]
        assert mine and max(mine) > 0x40, [hex(w) for w in words]
    deck.press(key)
    assert deck.rd(EFFECT_ACTIVE) == 0


def test_hold_latches_effect(deck):
    deck.press(HOLD, settle=0.5)
    assert deck.rd(EFFECT_HOLD) == 1 and "HOLD" in deck.text()
    deck.press(JET, settle=0.5)
    assert "-HOLD" in deck.text()
    deck.press(JET, settle=0.5)
    assert deck.rd(EFFECT_ACTIVE) == 0
    deck.press(HOLD, settle=0.5)
    assert deck.rd(EFFECT_HOLD) == 0


# -- TRACK, BACK, CUE, SEARCH, manual loop -----------------------------------

def _track(f):
    """The track number on the display (tx[14..12]), None while blank."""
    try:
        return int("".join(_DIGITS[f[i] & 0x7F] for i in (14, 13, 12)).strip() or "x")
    except (KeyError, ValueError):
        return None


def _wait(deck, pred, timeout=12.0):
    """Poll `pred(frame)` for `timeout` seconds of guest time."""
    end = deck.vnow() + timeout
    give_up = time.monotonic() + WALL_PER_GUEST_S * timeout
    while time.monotonic() < give_up:
        if pred(deck.last()):
            return True
        if deck.vnow() >= end:
            break
        deck.vsleep(0.2)
    return False


def _to_track1(deck):
    """The tone stick has 3 tracks (35 s, 20 s, 20 s); the loop and search
    tests want the long one. TRACK + wraps from the last track to the first."""
    for _ in range(4):
        if _track(deck.last()) == 1:
            return
        deck.press(TRACK_NEXT, settle=1.0)
        _wait(deck, lambda f: deck.seconds(f) is not None)
    raise AssertionError("never reached track 1")


def test_track_next_and_prev(deck):
    """TRACK + loads the next track (wrapping 3 -> 1) and plays it from the
    start. TRACK - restarts the current track; a second TRACK - within about
    a second goes to the previous one (wrapping 1 -> 3)."""
    _to_track1(deck)
    deck.mid_track(left=18.0)
    def loaded(n, long=False):
        assert _wait(deck, lambda f: _track(f) == n and (deck.seconds(f) or 0) > (30 if long else 15)), \
            (n, _track(deck.last()), deck.seconds(deck.last()))

    deck.press(TRACK_NEXT, settle=0.5)
    loaded(2)
    ts = deck.times(1.5)
    assert ts[0] - ts[-1] > 0.8, ts                     # playing
    deck.press(TRACK_NEXT, settle=0.5)
    loaded(3)
    deck.press(TRACK_NEXT, settle=0.5)
    loaded(1, long=True)
    deck.vsleep(3)
    deck.press(TRACK_PREV, settle=0.5)                  # restart, same track
    loaded(1, long=True)
    deck.vsleep(3)
    deck.press(TRACK_PREV, ms=100, settle=0.1)          # quick pair: previous
    deck.press(TRACK_PREV, ms=100, settle=0.5)
    loaded(3)
    _to_track1(deck)


def test_back_goes_to_root(deck):
    """BACK leaves the track for the folder browser: the display shows ROOT."""
    _to_track1(deck)
    deck.mid_track(left=18.0)
    t0 = deck.vnow()
    deck.press(BACK, settle=0.3)
    seen = [deck.text(f) for t, f in deck.frames if t >= t0]
    assert any("ROOT" in x for x in seen), sorted(set(seen))
    deck.vsleep(3)
    deck.press(PUSH, settle=3.0)                        # load the track again


def test_cue(deck):
    """CUE while paused sets the cue point; CUE while playing jumps back to
    it and pauses there; holding CUE plays (preview) and returns on release."""
    _to_track1(deck)
    deck.mid_track(left=18.0)
    deck.press(PLAY, settle=1.0)                          # pause mid track
    ts = deck.times(1.0)
    assert max(ts) - min(ts) < 0.05, ts
    cue = ts[-1]
    deck.press(CUE, ms=200, settle=0.8)                   # set the cue point here
    deck.press(PLAY, settle=3.0)
    played = deck.times(1.5)
    assert played[0] - played[-1] > 0.8 and played[-1] < cue - 1.0, (cue, played)
    deck.press(CUE, ms=200, settle=1.0)                   # back-cue
    ts = deck.times(1.5)
    assert max(ts) - min(ts) < 0.05 and abs(ts[-1] - cue) < 0.1, (cue, ts)
    assert deck.last()[105] & 0x08                        # CUE lamp lit
    t0 = deck.schedule([(0, "0x0e:64:2500:or")])          # hold: preview plays
    deck.vsleep_until(t0 + 2.3)
    ts = deck.times_between(t0 + 1.8, t0 + 2.3)
    assert ts and cue - ts[-1] > 1.2, (cue, ts)
    deck.vsleep_until(t0 + 4.0)                           # released: back at the cue
    ts = deck.times(1.5)
    assert max(ts) - min(ts) < 0.05 and abs(ts[-1] - cue) < 0.1, (cue, ts)


def test_search_transport(deck):
    """Holding SEARCH + scans forward and SEARCH - backward (the REMAIN time
    runs down fast / up); on release normal playback resumes."""
    _to_track1(deck)
    deck.mid_track(left=26.0)
    start = deck.seconds(deck.last())
    t0 = deck.schedule([(0, "0x0f:16:1200:or")])
    deck.vsleep_until(t0 + 1.1)
    ts = deck.times_between(t0, t0 + 1.1)
    assert start - min(ts) > 4, (start, ts)               # normal play is ~1 s
    deck.vsleep_until(t0 + 2.0)
    ts = deck.times(1.5)
    assert 0.8 < ts[0] - ts[-1] < 2.2, ts                 # back to 1x
    deck.mid_track(left=26.0)
    start = deck.seconds(deck.last())
    t0 = deck.schedule([(0, "0x0f:32:1800:or")])
    deck.vsleep_until(t0 + 1.7)
    ts = deck.times_between(t0, t0 + 1.7)
    assert max(ts) - start > 2, (start, ts)               # REMAIN counts up
    deck.vsleep_until(t0 + 2.6)
    ts = deck.times(1.5)
    assert 0.8 < ts[0] - ts[-1] < 2.2, ts


def test_manual_loop_in_out(deck):
    """LOOP IN then LOOP OUT sets a manual loop as long as the time between
    the presses (the beat-loop tests only cover the automatic one)."""
    _to_track1(deck)
    deck.mid_track(left=26.0)
    assert deck.rd(LOOP_ACTIVE) == 0
    deck.press(LOOP_IN, ms=150, settle=2.9)
    assert deck.rd(LOOP_IN_SET) == 1 and deck.rd(LOOP_ACTIVE) == 0
    deck.press(LOOP_OUT, ms=150, settle=0.3)
    assert deck.rd(LOOP_ACTIVE) == 1
    wraps = _wraps(deck.times(8.0))
    assert len(wraps) >= 2 and all(abs(w - 3.05) < 0.4 for w in wraps), wraps
    assert max(wraps) - min(wraps) < 0.1, wraps
    deck.press(RELOOP)
    assert deck.rd(LOOP_ACTIVE) == 0 and not _wraps(deck.times(2.5))


# -- tempo range, master tempo, tempo slider, source select -------------------

def _tempo(f):
    """(sign, percent) of the TEMPO readout: tx[68..66] are the digits left to
    right, tx[103] 0x20 / 0x10 the decimal point (0.00 / 00.0 in WIDE), 0x80
    the leading 1 and 0x03 / 0x02 the sign."""
    n = int("".join(_DIGITS[f[i] & 0x7F] for i in (68, 67, 66)))
    v = n / 100 if f[103] & 0x20 else n / 10
    v += 10 if f[103] & 0x80 else 0
    return {3: "+", 2: "-", 0: ""}.get(f[103] & 3, "?"), v


def _slider(deck, pos):
    sys.path.insert(0, str(ROOT / "app"))
    from controls import WordSlider  # noqa: E402
    face = json.loads((ROOT / "app/faces/cdj400/face.json").read_text())
    WordSlider(deck.send, int(face["slider"]["report"], 16),
               invert=face["slider"]["invert"]).set(pos)
    deck.vsleep(1.5)


def _badge(f):
    return [v for k, v in RANGE_BADGE.items() if f[102] & k]


def test_tempo_range_and_slider(deck):
    """TEMPO RANGE cycles 10 -> 16 -> 6 -> 10 with a USB source (the badge in
    tx[102], range word 0x3111569a). The slider (WordSlider on report word
    0x04, centre reference 0x06) drives the readout: the bottom is '+', the
    top '-', the centre 0.00, and the span is that of the range."""
    assert deck.rd(TEMPO_RANGE_X, "h") == 200 and _badge(deck.last()) == ["10"]
    _slider(deck, 0.75)
    assert _tempo(deck.last()) == ("+", pytest.approx(5.10, abs=0.03))
    _slider(deck, 0.25)
    sign, v = _tempo(deck.last())
    assert sign == "-" and abs(v - 5.10) < 0.03
    _slider(deck, 0.75)
    seen = []
    for want_word, want_pct in ((320, 8.15), (300, 3.06), (200, 5.10)):
        deck.press(TEMPO_RANGE, settle=1.5)
        seen.append(_badge(deck.last())[0])
        assert deck.rd(TEMPO_RANGE_X, "h") == want_word
        assert _tempo(deck.last()) == ("+", pytest.approx(want_pct, abs=0.03))
    assert seen == ["16", "6", "10"]
    _slider(deck, 0.5)
    assert _tempo(deck.last()) == ("", 0.0)


def test_master_tempo_indicator(deck):
    f = deck.last()
    assert not f[105] & 0x80 and not f[103] & 0x08
    deck.press(MASTER_TEMPO, settle=1.0)
    f = deck.last()
    assert f[105] & 0x80 and f[103] & 0x08                # MTL lamp, MT badge
    deck.press(MASTER_TEMPO, settle=1.0)
    f = deck.last()
    assert not f[105] & 0x80 and not f[103] & 0x08


def test_usb_disc_source_select(deck):
    """The USB key (0x0f:0x01) toggles the source USB <-> CD. With no disc
    the CD side shows its message, the panel keeps answering, the DISC key
    (0x0f:0x02) does nothing, and TEMPO RANGE gains WIDE (10 -> 16 -> WIDE ->
    6). Selecting USB again remounts the stick and playback resumes."""
    assert deck.rd(SOURCE_USB) == 1 and deck.last()[105] & 0x01
    _slider(deck, 0.75)
    deck.press(USB, settle=3.0)
    assert deck.rd(SOURCE_USB) == 0 and not deck.last()[105] & 0x01
    deck.press(DISC, settle=2.0)                  # no disc: nothing happens
    assert deck.rd(SOURCE_USB) == 0
    badges = []
    for _ in range(4):
        deck.press(TEMPO_RANGE, settle=1.5)
        badges.append(_badge(deck.last())[0])
        if badges[-1] == "WIDE":
            assert deck.rd(TEMPO_WIDE) == 1
            sign, v = _tempo(deck.last())
            assert sign == "+" and abs(v - 51.0) < 0.3, (sign, v)
    assert badges == ["16", "WIDE", "6", "10"], badges
    _slider(deck, 0.5)
    deck.press(USB, settle=6.0)
    assert deck.rd(SOURCE_USB) == 1 and deck.last()[105] & 0x01
    deck.mid_track(left=12.0, timeout=90)
    ts = deck.times(2.0)
    assert ts[0] - ts[-1] > 1.0, ts
