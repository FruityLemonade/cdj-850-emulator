# SPDX-License-Identifier: GPL-2.0-or-later
"""scripts/media/make_usb_image.py --fs exfat (scripts/media/exfat_image.py):
build images in every layout and read them back with an independent exFAT
reader written from the specification, checking every checksum on the way."""
import struct
import zlib

import pytest

from helpers import run_script

SECTOR = 512
LONG = "A Long Track Name With Ümlauts and more than fifteen chars.flac"
FRAG = "Contents/" + LONG


def _r32(c, b):
    return ((((c & 1) << 31) | (c >> 1)) + b) & 0xFFFFFFFF


def _r16(c, b):
    return ((((c & 1) << 15) | (c >> 1)) + b) & 0xFFFF


class ExFat:
    """Read-only exFAT from the 2019 specification: enough to list and read."""

    def __init__(self, vol):
        self.v = vol
        assert vol[3:11] == b"EXFAT   " and vol[510:512] == b"\x55\xaa"
        assert vol[11:64] == bytes(53)
        (self.part_off, self.length, self.fat_off, self.fat_len, self.heap,
         self.count, self.root, _) = struct.unpack_from("<QQIIIIII", vol, 64)
        assert vol[108] == 9 and vol[110] == 1
        self.cb = SECTOR << vol[109]
        for base in (0, 12):                      # main and backup boot regions
            c = 0
            for i, b in enumerate(vol[base * SECTOR:(base + 11) * SECTOR]):
                if i not in (106, 107, 112):
                    c = _r32(c, b)
            sums = struct.unpack_from("<128I", vol, (base + 11) * SECTOR)
            assert set(sums) == {c}
            for s in range(1, 9):
                o = (base + s) * SECTOR
                assert vol[o + 508:o + 512] == b"\x00\x00\x55\xaa"
        self.used = set()

    def fat(self, c):
        return struct.unpack_from("<I", self.v, self.fat_off * SECTOR + c * 4)[0]

    def clusters(self, first, length, nofat):
        n = -(-length // self.cb)
        if nofat:
            return list(range(first, first + n))
        out, c = [], first
        while c < 0xFFFFFFF7:
            out.append(c)
            c = self.fat(c)
        assert len(out) == n
        return out

    def read_chain(self, first):
        """A whole FAT chain (the root directory has no recorded length)."""
        out, c = [], first
        while c < 0xFFFFFFF7:
            out.append(c)
            c = self.fat(c)
        return self.read(first, len(out) * self.cb, False)

    def read(self, first, length, nofat):
        if length == 0:
            return b""
        cl = self.clusters(first, length, nofat)
        self.used.update(cl)
        h = self.heap * SECTOR
        return b"".join(self.v[h + (c - 2) * self.cb:h + (c - 1) * self.cb] for c in cl)[:length]

    def entries(self, raw):
        """Yield (primary type, entry set bytes) and check every set checksum."""
        o = 0
        while o < len(raw) and raw[o] != 0:
            t = raw[o]
            if t == 0x85:
                n = raw[o + 1]
                es = raw[o:o + 32 * (n + 1)]
                c = 0
                for i, b in enumerate(es):
                    if i not in (2, 3):
                        c = _r16(c, b)
                assert struct.unpack_from("<H", es, 2)[0] == c
                yield t, es
                o += len(es)
            else:
                yield t, raw[o:o + 32]
                o += 32

    def upcase(self, data):
        m, ch, words = {}, 0, struct.unpack("<%dH" % (len(data) // 2), data)
        i = 0
        while i < len(words):
            if words[i] == 0xFFFF:
                ch += words[i + 1]
                i += 2
                continue
            m[ch] = words[i]
            ch += 1
            i += 1
        return m

    def listdir(self, first=None, length=None, nofat=False):
        raw = self.read(first, length, nofat) if first else self.read_chain(self.root)
        out = {}
        for t, es in self.entries(raw):
            if t == 0x81:
                f, ln = struct.unpack_from("<IQ", es, 20)
                self.bitmap = self.read(f, ln, False)
            elif t == 0x82:
                cs, = struct.unpack_from("<I", es, 4)
                f, ln = struct.unpack_from("<IQ", es, 20)
                data = self.read(f, ln, False)
                c = 0
                for b in data:
                    c = _r32(c, b)
                assert c == cs
                self.up = self.upcase(data)
            elif t == 0x83:
                self.label = es[2:2 + 2 * es[1]].decode("utf-16-le")
            elif t == 0x85:
                attr, = struct.unpack_from("<H", es, 4)
                s = es[32:64]
                assert s[0] == 0xC0
                nlen, nhash = s[3], struct.unpack_from("<H", s, 4)[0]
                valid, = struct.unpack_from("<Q", s, 8)
                first_c, length = struct.unpack_from("<IQ", s, 20)
                name = b"".join(es[64 + 32 * i + 2:64 + 32 * i + 32]
                                for i in range(es[1] - 1)).decode("utf-16-le")[:nlen]
                h = 0
                for ch in name:
                    u = self.up.get(ord(ch), ord(ch))
                    h = _r16(_r16(h, u & 0xFF), u >> 8)
                assert h == nhash, name
                assert valid == length
                out[name] = (attr, first_c, length, bool(s[1] & 2))
        return out

    def get(self, path):
        d = self.listdir()
        parts = path.strip("/").split("/")
        for i, p in enumerate(parts):
            attr, first, length, nofat = d[p]
            if i == len(parts) - 1:
                return (attr, first, length, nofat), self.read(first, length, nofat)
            assert attr & 0x10
            d = self.listdir(first, length, nofat)

    def walk(self, d=None):
        """Read every directory and file, so `used` holds every allocated cluster."""
        for attr, first, length, nofat in (self.listdir() if d is None else d).values():
            if attr & 0x10:
                self.walk(self.listdir(first, length, nofat))
            else:
                self.read(first, length, nofat)

    def bitmap_matches(self):
        self.walk()
        bits = {c for c in range(2, self.count + 2)
                if self.bitmap[(c - 2) >> 3] >> ((c - 2) & 7) & 1}
        return bits == self.used


@pytest.fixture(scope="module")
def media(tmp_path_factory):
    src = tmp_path_factory.mktemp("media")
    (src / "PIONEER" / "rekordbox").mkdir(parents=True)
    (src / "PIONEER" / "rekordbox" / "export.pdb").write_bytes(b"\x00\x01" * 3000)
    (src / "Contents").mkdir()
    (src / "Contents" / LONG).write_bytes(bytes(range(256)) * 800)
    (src / "README.TXT").write_bytes(b"hello")
    (src / "empty.dat").write_bytes(b"")
    return src


def build(media, tmp_path, *opts):
    out = tmp_path / "usb.img"
    r = run_script("scripts/media/make_usb_image.py", media, out, 32, "--fs", "exfat", *opts)
    assert r.returncode == 0, r.stderr
    assert "4 files" in r.stdout
    return out.read_bytes()


def volume_of(image, layout):
    if layout == "super":
        return image
    if layout == "mbr":
        assert image[0x1FE:0x200] == b"\x55\xaa"
        _, _, ptype, _, lba, count = struct.unpack_from("<B3sB3sII", image, 0x1BE)
        assert ptype == 0x07
        return image[lba * SECTOR:(lba + count) * SECTOR]
    assert image[0x1C2] == 0xEE
    hdr = image[SECTOR:2 * SECTOR]
    assert hdr[:8] == b"EFI PART"
    h = bytearray(hdr[:92])
    crc, = struct.unpack_from("<I", h, 16)
    h[16:20] = bytes(4)
    assert zlib.crc32(h) & 0xFFFFFFFF == crc
    ents = image[2 * SECTOR:34 * SECTOR]
    assert zlib.crc32(ents) & 0xFFFFFFFF == struct.unpack_from("<I", hdr, 88)[0]
    first, last = struct.unpack_from("<QQ", ents, 32)
    assert image[-SECTOR:][:8] == b"EFI PART"
    return image[first * SECTOR:(last + 1) * SECTOR]


@pytest.mark.parametrize("layout", ["mbr", "super", "gpt"])
def test_layouts_read_back(media, tmp_path, layout):
    image = build(media, tmp_path, "--exfat-layout", layout, "--exfat-cluster-kb", "4",
                  "--exfat-fragment", FRAG)
    assert len(image) == 32 * 1024 * 1024
    vol = volume_of(image, layout)
    fs = ExFat(vol)
    lba = {"super": 0, "mbr": 2048, "gpt": 2048}[layout]
    assert fs.part_off == lba
    root = fs.listdir()
    assert fs.label == "CDJ"
    assert {"PIONEER", "Contents", "README.TXT", "empty.dat"} <= set(root)
    assert fs.get("README.TXT")[1] == b"hello"
    assert fs.get("empty.dat")[0][1:3] == (0, 0)
    assert fs.get("PIONEER/rekordbox/export.pdb")[1] == b"\x00\x01" * 3000
    (attr, first, length, nofat), data = fs.get(FRAG)
    assert data == bytes(range(256)) * 800
    cl = fs.clusters(first, length, nofat)
    assert not nofat and any(b - a != 1 for a, b in zip(cl, cl[1:])), "not fragmented"
    assert fs.get("README.TXT")[0][3], "a contiguous file is NoFatChain"
    assert fs.bitmap_matches()


def test_upcase_table_covers_the_bmp(media, tmp_path):
    fs = ExFat(volume_of(build(media, tmp_path, "--exfat-layout", "super"), "super"))
    fs.listdir()
    assert fs.up[ord("a")] == ord("A") and fs.up[ord("ü")] == ord("Ü")
    assert fs.up[ord("я")] == ord("Я")
    assert ord("A") not in fs.up and ord("ß") not in fs.up


def test_big_clusters(media, tmp_path):
    fs = ExFat(volume_of(build(media, tmp_path, "--exfat-cluster-kb", "128"), "mbr"))
    assert fs.cb == 128 * 1024
    assert fs.get(FRAG)[1] == bytes(range(256)) * 800
    assert fs.bitmap_matches()
