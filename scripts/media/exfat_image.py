#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Write an exFAT volume (and the disk around it) from a folder, in pure Python.

For the CDJ-850 `exfat` mod's test sticks: no mkfs.exfat, no mounting, the
same bytes on macOS and Linux. It writes what the exFAT specification
(Microsoft, 2019) requires and nothing optional:

  main and backup boot regions (boot sector, 8 extended boot sectors, OEM
  parameters, reserved sector, boot checksum), one FAT, the allocation bitmap,
  an up-case table (the whole BMP, from Python's own case mapping, compressed), the root directory with volume label, bitmap and up-case entries,
  then directories and files as File / Stream Extension / File Name entry sets
  with their set checksums and name hashes.

Files are contiguous with NoFatChain set (what Windows and macOS write for a
file copied in one go), unless `fragment` names them: those get every other
free cluster and a FAT chain, so a reader has to walk the FAT.

Disk layouts: "mbr" (one partition of type 0x07 at `part_lba`), "super" (no
partition table, the volume starts at LBA 0) and "gpt" (protective MBR, a GPT
with one Microsoft basic data partition, and the backup GPT at the end).

  python scripts/media/exfat_image.py <media_dir> <out.img> [size_mb]
      [--layout mbr|super|gpt] [--cluster-kb N] [--part-lba N]
      [--label NAME] [--fragment PATH ...]
"""
import argparse
import os
import struct
import sys
import uuid
import zlib

SECTOR = 512
SECTOR_SHIFT = 9
EOC = 0xFFFFFFFF
ATTR_DIR = 0x10
ATTR_ARCHIVE = 0x20
BASIC_DATA = uuid.UUID("EBD0A0A2-B9E5-4433-87C0-68B6B72699C7")
# 2026-01-01 00:00:00 as an exFAT timestamp (DOS date/time, year from 1980)
STAMP = ((2026 - 1980) << 25) | (1 << 21) | (1 << 16)


def _rot32(c, b):
    return ((((c & 1) << 31) | (c >> 1)) + b) & 0xFFFFFFFF


def _rot16(c, b):
    return ((((c & 1) << 15) | (c >> 1)) + b) & 0xFFFF


def boot_checksum(region):
    """Checksum of sectors 0..10 of a boot region, skipping VolumeFlags and PercentInUse."""
    c = 0
    for i, b in enumerate(region[:11 * SECTOR]):
        if i in (106, 107, 112):
            continue
        c = _rot32(c, b)
    return c


UPCASE_END = 0x10000


def upcase_map():
    """Character -> upper case over the whole BMP, where Python's is one BMP character."""
    m = {}
    for ch in range(UPCASE_END):
        if 0xD800 <= ch < 0xE000:
            continue
        up = chr(ch).upper()
        if len(up) == 1 and ord(up) != ch and ord(up) < 0x10000:
            m[ch] = ord(up)
    return m


def upcase_table():
    """The compressed up-case table: identity runs as 0xFFFF, count."""
    m = upcase_map()
    out = []
    ch = 0
    while ch < UPCASE_END:
        if ch in m:
            out.append(m[ch])
            ch += 1
            continue
        run = ch
        while run < UPCASE_END and run not in m:
            run += 1
        if run - ch > 2:
            out += [0xFFFF, run - ch]
        else:
            out += list(range(ch, run))
        ch = run
    return struct.pack("<%dH" % len(out), *out)


def table_checksum(data):
    c = 0
    for b in data:
        c = _rot32(c, b)
    return c


def name_hash(name, up):
    h = 0
    for ch in name:
        u = up.get(ord(ch), ord(ch))
        h = _rot16(h, u & 0xFF)
        h = _rot16(h, u >> 8)
    return h


def set_checksum(entries):
    c = 0
    for i, b in enumerate(entries):
        if i in (2, 3):
            continue
        c = _rot16(c, b)
    return c


class Volume:
    """An exFAT volume of `sectors` sectors, built in a sparse file at `offset`."""

    def __init__(self, f, offset, sectors, cluster_bytes, label, part_offset):
        if cluster_bytes < SECTOR or cluster_bytes & (cluster_bytes - 1):
            raise ValueError("cluster size must be a power of two >= 512")
        self.f, self.off, self.sectors = f, offset, sectors
        self.cb = cluster_bytes
        self.spc = cluster_bytes // SECTOR
        self.label, self.part_offset = label, part_offset
        self.fat_offset = 128
        # Solve the cluster count with the FAT in front of an aligned heap.
        clusters = (sectors - self.fat_offset) // self.spc
        while True:
            fat_len = -(-(clusters + 2) * 4 // SECTOR)
            heap = self.fat_offset + fat_len
            heap = -(-heap // self.spc) * self.spc
            fit = (sectors - heap) // self.spc
            if fit >= clusters:
                break
            clusters = fit
        self.fat_len, self.heap, self.clusters = fat_len, heap, clusters
        self.fat = [0] * (clusters + 2)
        self.fat[0], self.fat[1] = 0xFFFFFFF8, EOC
        self.used = bytearray(clusters)       # 1 per allocated cluster (index = cluster - 2)
        self.next_free = 2
        self.up = upcase_map()

    # --- clusters -----------------------------------------------------------
    def _write(self, sector, data):
        self.f.seek(self.off + sector * SECTOR)
        self.f.write(data)

    def cluster_sector(self, c):
        return self.heap + (c - 2) * self.spc

    def alloc(self, count, fragmented=False):
        """`count` clusters: contiguous from the first free one, or every other free one."""
        out = []
        c = self.next_free
        while len(out) < count:
            if c >= self.clusters + 2:
                raise ValueError("volume full")
            if not self.used[c - 2]:
                out.append(c)
                self.used[c - 2] = 1
                c += 2 if fragmented else 1
            else:
                c += 1
        if not fragmented:
            self.next_free = out[-1] + 1
        else:
            while self.next_free < self.clusters + 2 and self.used[self.next_free - 2]:
                self.next_free += 1
        return out

    def chain(self, clusters):
        for a, b in zip(clusters, clusters[1:]):
            self.fat[a] = b
        self.fat[clusters[-1]] = EOC

    def write_clusters(self, clusters, data):
        for i, c in enumerate(clusters):
            piece = data[i * self.cb:(i + 1) * self.cb]
            if piece:
                self._write(self.cluster_sector(c), piece)

    def store(self, data, fragmented=False, chained=False):
        """Allocate and write `data`. Returns (first cluster, no_fat_chain)."""
        if not data:
            return 0, False
        n = -(-len(data) // self.cb)
        cl = self.alloc(n, fragmented)
        self.write_clusters(cl, data)
        contiguous = cl == list(range(cl[0], cl[0] + n))
        if fragmented or chained or not contiguous:
            self.chain(cl)
            return cl[0], False
        return cl[0], True

    # --- directory entries --------------------------------------------------
    def entry_set(self, name, attr, first, nofat, length, valid=None):
        name16 = name.encode("utf-16-le")
        if not 1 <= len(name) <= 255:
            raise ValueError("bad name length: %r" % name)
        parts = [name16[i:i + 30] for i in range(0, len(name16), 30)]
        n2 = 1 + len(parts)
        f = bytearray(32)
        f[0] = 0x85
        f[1] = n2
        struct.pack_into("<H", f, 4, attr)
        struct.pack_into("<III", f, 8, STAMP, STAMP, STAMP)
        s = bytearray(32)
        s[0] = 0xC0
        s[1] = 0x01 | (0x02 if nofat else 0)
        s[3] = len(name)
        struct.pack_into("<H", s, 4, name_hash(name, self.up))
        struct.pack_into("<Q", s, 8, length if valid is None else valid)
        struct.pack_into("<IQ", s, 20, first, length)
        out = f + s
        for p in parts:
            e = bytearray(32)
            e[0] = 0xC1
            e[2:2 + len(p)] = p
            out += e
        struct.pack_into("<H", out, 2, set_checksum(out))
        return bytes(out)

    def directory(self, entries, fragmented=False):
        """Store a directory's entries (plus room for the end marker). Returns (first, nofat, length)."""
        raw = b"".join(entries)
        size = max(self.cb, -(-(len(raw) + 32) // self.cb) * self.cb)
        data = raw + bytes(size - len(raw))
        first, nofat = self.store(data, fragmented)
        return first, nofat, size

    # --- the whole volume ---------------------------------------------------
    def build(self, src, fragment=()):
        """Write the boot regions, FAT, bitmap, up-case table and `src`'s tree."""
        fragment = {p.strip("/").replace(os.sep, "/") for p in fragment}
        bitmap_len = -(-self.clusters // 8)
        bitmap_cl = self.alloc(-(-bitmap_len // self.cb))
        bitmap_first = bitmap_cl[0]
        self.chain(bitmap_cl)
        up = upcase_table()
        up_first, _ = self.store(up, chained=True)
        # The root directory comes first in the heap after the bitmap and up-case
        # table; it is written last, once its children are known.
        root_cl = self.alloc(1)
        root_first = root_cl[0]
        stats = {"files": 0}

        def walk(path, rel):
            entries = []
            for name in sorted(os.listdir(path)):
                full = os.path.join(path, name)
                r = (rel + "/" + name).lstrip("/")
                frag = r in fragment
                if os.path.isdir(full):
                    first, nofat, length = self.directory(walk(full, r), frag)
                    entries.append(self.entry_set(name, ATTR_DIR, first, nofat, length))
                else:
                    with open(full, "rb") as fh:
                        data = fh.read()
                    first, nofat = self.store(data, frag)
                    entries.append(self.entry_set(name, ATTR_ARCHIVE, first, nofat, len(data)))
                    stats["files"] += 1
            return entries

        children = walk(src, "")
        label = bytearray(32)
        label[0] = 0x83
        lab16 = self.label.encode("utf-16-le")[:22]
        label[1] = len(lab16) // 2
        label[2:2 + len(lab16)] = lab16
        bm = bytearray(32)
        bm[0] = 0x81
        struct.pack_into("<IQ", bm, 20, bitmap_first, bitmap_len)
        uc = bytearray(32)
        uc[0] = 0x82
        struct.pack_into("<I", uc, 4, table_checksum(up))
        struct.pack_into("<IQ", uc, 20, up_first, len(up))
        root = bytes(label) + bytes(bm) + bytes(uc) + b"".join(children)
        need = -(-(len(root) + 32) // self.cb)
        if need > 1:
            root_cl += self.alloc(need - 1)
        self.chain(root_cl)
        self.write_clusters(root_cl, root + bytes(need * self.cb - len(root)))

        bitmap = bytearray(bitmap_len)
        for i, u in enumerate(self.used):
            if u:
                bitmap[i >> 3] |= 1 << (i & 7)
        self.write_clusters(bitmap_cl, bytes(bitmap))
        fat = struct.pack("<%dI" % len(self.fat), *self.fat)
        self._write(self.fat_offset, fat)
        region = self.boot_region(root_first, sum(self.used))
        self._write(0, region)
        self._write(12, region)
        return stats["files"]

    def boot_region(self, root_first, used):
        vbr = bytearray(SECTOR)
        vbr[0:3] = b"\xEB\x76\x90"
        vbr[3:11] = b"EXFAT   "
        struct.pack_into("<QQIIIIII", vbr, 64, self.part_offset, self.sectors,
                         self.fat_offset, self.fat_len, self.heap, self.clusters,
                         root_first, 0x43444A38)
        struct.pack_into("<HH", vbr, 104, 0x0100, 0)
        vbr[108] = SECTOR_SHIFT
        vbr[109] = self.spc.bit_length() - 1
        vbr[110] = 1
        vbr[111] = 0x80
        vbr[112] = min(100, used * 100 // max(1, self.clusters))
        vbr[120:510] = b"\xF4" * 390
        vbr[510:512] = b"\x55\xAA"
        region = bytearray(vbr)
        for _ in range(8):
            ext = bytearray(SECTOR)
            ext[508:512] = b"\x00\x00\x55\xAA"
            region += ext
        region += bytes(2 * SECTOR)                  # OEM parameters, reserved
        c = boot_checksum(region)
        region += struct.pack("<I", c) * (SECTOR // 4)
        return bytes(region)


def _gpt(total, first, last, disk_guid, part_guid):
    entries = bytearray(128 * 128)
    e = bytearray(128)
    e[0:16] = BASIC_DATA.bytes_le
    e[16:32] = part_guid.bytes_le
    struct.pack_into("<QQQ", e, 32, first, last, 0)
    name = "CDJ EXFAT".encode("utf-16-le")
    e[56:56 + len(name)] = name
    assert len(e) == 128
    entries[0:128] = e
    ecrc = zlib.crc32(entries) & 0xFFFFFFFF

    def header(my, alt, entries_lba):
        h = bytearray(SECTOR)
        h[0:8] = b"EFI PART"
        struct.pack_into("<IIIIQQQQ", h, 8, 0x00010000, 92, 0, 0, my, alt, 34, total - 34)
        h[56:72] = disk_guid.bytes_le
        struct.pack_into("<QIII", h, 72, entries_lba, 128, 128, ecrc)
        struct.pack_into("<I", h, 16, zlib.crc32(h[:92]) & 0xFFFFFFFF)
        return bytes(h)

    return header(1, total - 1, 2), header(total - 1, 1, total - 33), bytes(entries)


def make_image(src, out, size_mb=256, layout="mbr", cluster_kb=32, part_lba=2048,
               label="CDJ", fragment=()):
    """Write `out`, a disk image of `size_mb` MB holding `src` on exFAT. Returns the file count."""
    total = size_mb * 1024 * 1024 // SECTOR
    if layout == "super":
        start, count = 0, total
    elif layout == "mbr":
        start, count = part_lba, total - part_lba
    elif layout == "gpt":
        start, count = 2048, total - 2048 - 34
    else:
        raise ValueError("layout: mbr, super or gpt")
    with open(out, "wb") as f:
        f.truncate(total * SECTOR)
        vol = Volume(f, start * SECTOR, count, int(cluster_kb * 1024), label, start)
        n = vol.build(src, fragment)
        if layout in ("mbr", "gpt"):
            mbr = bytearray(SECTOR)
            if layout == "mbr":
                entry = struct.pack("<B3sB3sII", 0x80, b"\xfe\xff\xff", 0x07, b"\xfe\xff\xff",
                                    start, count)
            else:
                entry = struct.pack("<B3sB3sII", 0x00, b"\x00\x02\x00", 0xEE, b"\xff\xff\xff",
                                    1, min(total - 1, 0xFFFFFFFF))
            mbr[0x1BE:0x1CE] = entry
            mbr[0x1FE:0x200] = b"\x55\xaa"
            f.seek(0)
            f.write(mbr)
        if layout == "gpt":
            g = uuid.UUID(int=0x43444A38_0000_4000_8000_000000000001)
            p = uuid.UUID(int=0x43444A38_0000_4000_8000_000000000002)
            primary, backup, entries = _gpt(total, start, start + count - 1, g, p)
            f.seek(SECTOR)
            f.write(primary + entries)
            f.seek((total - 33) * SECTOR)
            f.write(entries + backup)
    return n, vol


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build an exFAT disk image of a folder.")
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("size_mb", nargs="?", type=int, default=256)
    ap.add_argument("--layout", choices=("mbr", "super", "gpt"), default="mbr")
    ap.add_argument("--cluster-kb", type=int, default=32)
    ap.add_argument("--part-lba", type=int, default=2048)
    ap.add_argument("--label", default="CDJ")
    ap.add_argument("--fragment", nargs="*", default=(),
                    help="paths (relative to src) to store fragmented, with a FAT chain")
    a = ap.parse_args(argv)
    n, vol = make_image(a.src, a.out, a.size_mb, a.layout, a.cluster_kb, a.part_lba,
                        a.label, a.fragment)
    print("%s: %d files, %d MB, exFAT (%s, %d KB clusters, %d clusters, heap at sector %d)"
          % (a.out, n, a.size_mb, a.layout, a.cluster_kb, vol.clusters, vol.heap))
    return 0


if __name__ == "__main__":
    sys.exit(main())
