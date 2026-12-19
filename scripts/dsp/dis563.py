#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Small DSP56300 disassembler. Pattern table (optable.txt) taken as data from
dsp56300/opcodeinfo.h; operand decoding written here.
usage: dis563.py <be24 payload> [start_pc] [end_pc]"""
import sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
CC = ["cc", "ge", "ne", "pl", "nn", "ec", "lc", "gt", "cs", "lt", "eq", "mi", "nr", "es", "ls", "le"]
R6 = {0: "x0", 1: "x1", 2: "y0", 3: "y1", 4: "x0", 5: "x1", 6: "y0", 7: "y1", 8: "a0", 9: "b0", 10: "a2", 11: "b2",
      12: "a1", 13: "b1", 14: "a", 15: "b", 0x2a: "ep", 0x30: "vba", 0x31: "sc", 0x38: "sz", 0x39: "sr", 0x3a: "omr",
      0x3b: "sp", 0x3c: "ssh", 0x3d: "ssl", 0x3e: "la", 0x3f: "lc"}
for i in range(8):
    R6[0x10 + i] = "r%d" % i; R6[0x18 + i] = "n%d" % i; R6[0x20 + i] = "m%d" % i


def reg(v):
    return R6.get(v, "?%02x" % v)


def load_table():
    t = []
    for line in open(os.environ.get("DIS563_OPTABLE", os.path.join(HERE, "optable.txt"))):
        name, pat, mn = line.rstrip("\n").split("|")
        if name in ("ResolveCache", "Parallel"):
            continue
        mask = val = 0
        for i, ch in enumerate(pat):
            bit = 23 - i
            if ch in "01":
                mask |= 1 << bit
                val |= int(ch) << bit
        t.append((name, pat, mn, mask, val, bin(mask).count("1")))
    return t


TAB = load_table()
NONPAR = sorted([e for e in TAB if not e[1].startswith("?" * 16) and not e[1].endswith("?" * 8)], key=lambda e: -e[5])
ALU = sorted([e for e in TAB if e[1].startswith("?" * 16)], key=lambda e: -e[5])
MOVE = sorted([e for e in TAB if e[1].endswith("?" * 8)], key=lambda e: -e[5])


def fields(pat, op):
    f = {}
    for i, ch in enumerate(pat):
        if ch in "01?":
            continue
        f[ch] = (f.get(ch, 0) << 1) | ((op >> (23 - i)) & 1)
    return f


def ea(mmmrrr, ext, space=""):
    m, r = (mmmrrr >> 3) & 7, mmmrrr & 7
    if m == 6:
        if r == 0:
            return space + "$%06x" % ext, True
        if r == 4:
            return "#$%06x" % ext, True
        return "?ea", False
    fm = ["(r{0})-n{0}", "(r{0})+n{0}", "(r{0})-", "(r{0})+", "(r{0})", "(r{0}+n{0})", None, "-(r{0})"][m]
    return space + fm.format(r), False


def alu_str(b):
    if b == 0:
        return ""
    for name, pat, mn, mask, val, _ in ALU:
        if (b & mask & 0xff) == (val & 0xff):
            f = fields(pat[16:].rjust(24, "?"), b)
            d = f.get("d", f.get("D", 0))
            D = "ab"[d]; O = "ba"[d]
            m = mn.split()[0]
            J3 = {0: O, 1: O, 2: "x", 3: "y", 4: "x0", 5: "y0", 6: "x1", 7: "y1"}
            if "J" in f and pat[16:].count("J") == 3:
                return "%s %s,%s" % (m, J3.get(f["J"], "?"), D)
            if "J" in f and pat[16:].count("J") == 2:
                return "%s %s,%s" % (m, ["x0", "y0", "x1", "y1"][f["J"]], D)
            if "J" in f:
                return "%s %s,%s" % (m, "xy"[f["J"]], D)
            if "Q" in f:
                q = ["x0,x0", "y0,y0", "x1,x0", "y1,y0", "x0,y1", "y0,x0", "x1,y0", "y1,x1"][f["Q"]]
                return "%s %s%s,%s" % (m, "-" if f.get("k") else "+", q, D)
            if mn.startswith("MAX"):
                return m + " a,b"
            return "%s %s" % (m, D)
    return "alu?%02x" % b


def move_str(op, ext):
    hi = op >> 8
    for name, pat, mn, mask, val, _ in MOVE:
        if (op & mask) == val:
            break
    else:
        return "move?%04x" % hi, False
    f = fields(pat, op)
    used = False
    if name == "Move_Nop":
        return "", False
    if name == "Ifcc" or name == "Ifcc_U":
        return "if%s%s" % (CC[f["C"]], ".u" if name == "Ifcc_U" else ""), False
    if name == "Move_xx":
        return "#$%02x,%s" % (f["i"], reg(f["d"])), False
    if name == "Mover":
        return "%s,%s" % (reg(f["e"]), reg(f["d"])), False
    if name == "Move_ea":
        return "(update %s)" % ea(f["M"] << 3 | f["R"], ext)[0], False
    if name in ("Movex_ea", "Movey_ea", "Movex_aa", "Movey_aa"):
        sp = "x:" if "x" in name else "y:"
        r = reg(f["d"])
        if "aa" in name:
            a = sp + "$%02x" % f["a"]
        else:
            a, used = ea(f["M"] << 3 | f["R"], ext, sp)
        return (("%s,%s" % (a, r)) if f["W"] else ("%s,%s" % (r, a))), used
    if name in ("Movel_ea", "Movel_aa"):
        L = ["a10", "b10", "x", "y", "a", "b", "ab", "ba"][f["L"]]
        if "aa" in name:
            a = "l:$%02x" % f["a"]
        else:
            a, used = ea(f["M"] << 3 | f["R"], ext, "l:")
        return (("%s,%s" % (a, L)) if f["W"] else ("%s,%s" % (L, a))), used
    if name == "Movexy":
        rx = f["R"]; ry = f["r"] + (0 if rx >= 4 else 4)
        mm = ["(r{0})", "(r{0})+n{0}", "(r{0})-", "(r{0})+"]
        ax = "x:" + mm[f["M"]].format(rx); ay = "y:" + mm[f["m"]].format(ry)
        ex = ["x0", "x1", "a", "b"][f["e"]]; fy = ["y0", "y1", "a", "b"][f["f"]]
        px = ("%s,%s" % (ax, ex)) if f["W"] else ("%s,%s" % (ex, ax))
        py = ("%s,%s" % (ay, fy)) if f["w"] else ("%s,%s" % (fy, ay))
        return px + " " + py, False
    if name == "Movexr_ea":
        a, used = ea(f["M"] << 3 | f["R"], ext, "x:")
        d1 = ["x0", "x1", "a", "b"][f["f"]]
        p1 = ("%s,%s" % (a, d1)) if f["W"] else ("%s,%s" % (d1, a))
        return p1 + " %s,%s" % ("ab"[f["d"]], ["y0", "y1"][f["F"]]), used
    if name == "Moveyr_ea":
        a, used = ea(f["M"] << 3 | f["R"], ext, "y:")
        d2 = ["y0", "y1", "a", "b"][f["f"]]
        p2 = ("%s,%s" % (a, d2)) if f["W"] else ("%s,%s" % (d2, a))
        return "%s,%s " % ("ab"[f["d"]], ["x0", "x1"][f["e"]]) + p2, used
    if name in ("Movexr_A", "Moveyr_A"):
        a, used = ea(f["M"] << 3 | f["R"], ext, "x:" if "x" in name else "y:")
        D = "ab"[f["d"]]
        return ("%s,%s x0,%s" % (D, a, D)) if "x" in name else ("y0,%s %s,%s" % (D, D, a)), used
    return "%s %s" % (name, f), False


def nonpar(op, ext, pc):
    for name, pat, mn, mask, val, _ in NONPAR:
        if (op & mask) == val:
            break
    else:
        return "dc $%06x" % op, 1
    f = fields(pat, op)
    m = mn.split()[0].lower()
    words = 1
    s = mn
    sp = "xy"[f.get("S", 0)] + ":" if "S" in f else ""

    def EA():
        nonlocal words
        a, u = ea(f["M"] << 3 | f["R"], ext, sp)
        if u: words = 2
        return a

    cc = CC[f["C"]] if "C" in f else ""
    if name.startswith(("Jcc_xxx", "Jscc_xxx", "Jmp_xxx", "Jsr_xxx")):
        s = "%s $%03x" % (m.replace("cc", cc), f["a"])
    elif name in ("Jmp_ea", "Jsr_ea", "Jcc_ea", "Jscc_ea"):
        a, u = ea(f["M"] << 3 | f["R"], ext)
        words = 2 if u else 1
        s = "%s %s" % (m.replace("cc", cc), a.replace("$", "$"))
    elif name.endswith("_xxxx") and name[0] == "B":
        words = 2
        d = ext - (1 << 24) if ext & 0x800000 else ext
        s = "%s $%04x" % (m.replace("cc", cc), (pc + d) & 0xffffff)
    elif name.endswith("_xxx") and name[0] == "B":
        a = f["a"]
        d = a - 512 if a & 256 else a
        s = "%s $%04x" % (m.replace("cc", cc), (pc + d) & 0xffffff)
    elif name.split("_")[0] in ("Jclr", "Jset", "Jsclr", "Jsset", "Brclr", "Brset", "Bsclr", "Bsset", "Bclr", "Bset",
                                "Bchg", "Btst"):
        base = name.split("_")[0].lower(); kind = name.split("_")[1]
        if kind == "ea": a = EA()
        elif kind == "aa": a = sp + "$%02x" % f["a"]
        elif kind == "pp": a = sp + "$ffffc0+%02x=$%06x" % (f["p"], 0xffffc0 + f["p"])
        elif kind == "qq": a = sp + "$%06x" % (0xffff80 + f["q"])
        else: a = reg(f["D"])
        s = "%s #%d,%s" % (base, f["b"], a)
        if base in ("jclr","jset","jsclr","jsset","brclr","brset","bsclr","bsset"):
            words = 2
            if base[0] == "j":
                s += ",$%04x" % ext
            else:
                d = ext - (1 << 24) if ext & 0x800000 else ext
                s += ",$%04x" % ((pc + d) & 0xffffff)
    elif name in ("Do_xxx", "Dor_xxx", "Rep_xxx"):
        n = (f.get("h", 0) << 8) | f["i"]
        s = "%s #%d" % (m, n)
        if m != "rep": words = 2; s += ",$%04x" % (ext + (pc if m == "dor" else 0))
    elif name in ("Do_S", "Rep_S", "Dor_S"):
        s = "%s %s" % (m, reg(f.get("D", f.get("d", 0))))
        if m != "rep": words = 2; s += ",$%04x" % ext
    elif name in ("Do_ea", "Do_aa", "Rep_ea", "Rep_aa"):
        a = EA() if name.endswith("ea") else sp + "$%02x" % f["a"]
        s = "%s %s" % (m, a)
        if m != "rep": words = 2; s += ",$%04x" % ext
    elif name in ("Movec_xx",):
        s = "movec #$%02x,%s" % (f["i"], reg(0x20 | f["D"]))
    elif name in ("Movec_ea", "Movec_aa"):
        a = EA() if name.endswith("ea") else sp + "$%02x" % f["a"]
        r = reg(0x20 | f["D"])
        s = "movec " + (("%s,%s" % (a, r)) if f["W"] else ("%s,%s" % (r, a)))
    elif name == "Movec_S1D2":
        a = reg(f["e"]); r = reg(0x20 | f["D"])
        s = "movec " + (("%s,%s" % (a, r)) if f["W"] else ("%s,%s" % (r, a)))
    elif name in ("Movem_ea", "Movem_aa"):
        sp = "p:"
        a = EA() if name.endswith("ea") else "p:$%02x" % f["a"]
        r = reg(f["d"])
        s = "movem " + (("%s,%s" % (a, r)) if f["W"] else ("%s,%s" % (r, a)))
    elif name.startswith("Movep"):
        if name == "Movep_Spp":
            p = "xy"[f["s"]] + ":$%06x" % (0xffffc0 + f["p"]); r = reg(f["d"])
        elif name in ("Movep_SXqq", "Movep_SYqq"):
            p = ("x:" if "X" in name else "y:") + "$%06x" % (0xffff80 + f["q"]); r = reg(f["d"])
        elif name in ("Movep_ppea", "Movep_eapp"):
            p = ("xy"[f["s"]] + ":" if "s" in f else "x:") + "$%06x" % (0xffffc0 + f["p"])
            sp = ("xy"[f["S"]] + ":") if name == "Movep_ppea" else "p:"
            r = EA()
        else:
            p = ("y:" if "Y" in name else "x:") + "$%06x" % (0xffff80 + f["q"])
            sp = ("xy"[f["S"]] + ":") if "S" in f else "p:"
            r = EA()
        s = "movep " + (("%s,%s" % (r, p)) if f["W"] else ("%s,%s" % (p, r)))
    elif name in ("Movex_Rnxxxx", "Movey_Rnxxxx"):
        words = 2
        a = "%s:(r%d+$%x)" % ("x" if "x" in name else "y", f["R"], ext); r = reg(f["D"])
        s = "move " + (("%s,%s" % (a, r)) if f["W"] else ("%s,%s" % (r, a)))
    elif name in ("Movex_Rnxxx", "Movey_Rnxxx"):
        d = f["a"]; d = d - 128 if d & 64 else d
        a = "%s:(r%d%+d)" % ("x" if "x" in name else "y", f["R"], d); r = reg(f["D"] | 0)
        s = "move " + (("%s,%s" % (a, r)) if f["W"] else ("%s,%s" % (r, a)))
    elif name in ("Andi", "Ori"):
        s = "%s #$%02x,%s" % (m.replace("(i)", "i"), f["i"], ["mr", "ccr", "omr", "eom"][f["E"]])
    elif name.endswith("_xxxx") and "o" in f:
        words = 2
        s = "%s #$%06x,%s" % (m, ext, "ab"[f.get("d", 0)])
    elif name.endswith("_xx") and "i" in f and "d" in f:
        s = "%s #$%02x,%s" % (m, f["i"], "ab"[f["d"]])
    elif name in ("Mpyi", "Mpyri", "Maci_xxxx", "Macri_xxxx"):
        words = 2
        s = "%s %s#$%06x,%s,%s" % (m, "-" if f.get("k") else "+", ext, ["x0", "y0", "x1", "y1"][f["q"]], "ab"[f["d"]])
    elif name == "Lua_ea":
        s = "lua %s,%s" % (ea(f["M"] << 3 | f["R"], 0)[0], reg(f["d"]))
    elif name == "Lua_Rn":
        a = f["a"]; a = a - 128 if a & 64 else a
        s = "lua (r%d%+d),%s" % (f["R"], a, reg(f["d"]))
    elif name in ("Tcc_S1D1", "Tcc_S2D2", "Tcc_S1D1S2D2"):
        s = "t%s %s" % (cc, f)
    elif name in ("Inc", "Dec"):
        s = "%s %s" % (m, "ab"[f["d"]])
    elif name in ("Asl_ii", "Asr_ii", "Lsl_ii", "Lsr_ii"):
        s = "%s #%d,%s" % (m, f["i"], "ab"[f["D"]]) if "S" not in f else "%s #%d,%s,%s" % (m, f["i"], "ab"[f["S"]], "ab"[f["D"]])
    elif name in ("Mpy_SD", "Mac_S", "Macr_S", "Mpyr_SD"):
        s = "%s %s%s,#%d,%s" % (m, "-" if f["k"] else "+", ["y1", "x0", "y0", "x1"][f["Q"]], f["s"], "ab"[f["d"]])
    elif name in ("Lra_xxxx",):
        words = 2; s = "lra $%04x,%s" % ((pc + ext) & 0xffffff, reg(f["d"]))
    else:
        s = "%s %s" % (mn, {k: v for k, v in f.items()})
        if name in ("Vsl", "Plock", "Punlock") and ((f.get("M", 0) << 3 | f.get("R", 0)) in (0x30, 0x34)):
            words = 2
    return s, words


def dis(op, ext, pc):
    if (op >> 20) != 0:
        mv, used = move_str(op, ext)
        a = alu_str(op & 0xff)
        txt = (a.ljust(22) + " " + mv).rstrip() if a else ("move " + mv if mv else "nop")
        return txt, 2 if used else 1
    return nonpar(op, ext, pc)


def main():
    b = open(sys.argv[1], "rb").read()
    w = [int.from_bytes(b[i:i + 3], "big") for i in range(0, len(b) - 2, 3)]
    start = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0
    end = int(sys.argv[3], 16) if len(sys.argv) > 3 else len(w)
    pc = start
    while pc < min(end, len(w)):
        op = w[pc]; ext = w[pc + 1] if pc + 1 < len(w) else 0
        txt, n = dis(op, ext, pc)
        raw = " ".join("%06x" % x for x in w[pc:pc + n])
        print("P:%04x  %-13s  %s" % (pc, raw, txt))
        pc += n


if __name__ == "__main__":
    main()
