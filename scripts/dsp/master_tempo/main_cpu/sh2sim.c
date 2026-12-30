/* SPDX-License-Identifier: GPL-2.0-or-later
 * Runs planned.c, compiled for SH-2A, and estimates its load on the SH7263 (200 MHz).
 *   sh2sim image.bin init push pull state speed_q16 in.raw out.raw hops [line fill cycles]      (addresses in hex)
 * Charges: 1 instruction per cycle (the chip can often pair two), mac.w 3, mac.l 4, multiplies 2, divs 36, divu 34,
 * taken branch 3 (2 with a delay slot), load used at once +1. 8 KB + 8 KB caches, 4 ways, 16-byte lines, write-back, emptied before
 * every 4th call (2 hops, 5.8 ms); a line fill costs 48 cycles, a write-back 36. Stops at an instruction it does not know. An estimate, not a deck. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define HOP 128
typedef uint32_t u; typedef int32_t s;
#define BASE 0x0DE00000u
#define SIZE (1u << 20)
static uint8_t M[SIZE]; static u r[16], pc, pr, mach, macl, T, Q, Mb, gbr; static uint64_t cyc, ins, imiss, dmiss, wb; static int fill = 48, ld = -1;
typedef struct { u tag[128][4]; uint64_t use[128][4]; char dirty[128][4]; } C; static C ic, dc; static uint64_t tick;
static void touch(C *c, u a, int w, uint64_t *miss)
{
    int e = a >> 4 & 127, v = 0; u t = (a >> 4) + 1;
    for (int i = 0; i < 4; i++) { if (c->tag[e][i] == t) { c->use[e][i] = ++tick; c->dirty[e][i] |= w; return; } if (c->use[e][i] < c->use[e][v]) v = i; }
    if (c->dirty[e][v]) { wb++; cyc += fill * 3 / 4; }
    c->tag[e][v] = t; c->use[e][v] = ++tick; c->dirty[e][v] = w; ++*miss; cyc += fill;
}
static uint8_t *ptr(u a, int n) { if (a < BASE || a >= BASE + SIZE - 4 || a % n) { fprintf(stderr, "bad address %x at %x\n", a, pc - 2); exit(2); } return M + a - BASE; }
static u L(u a, int n) { uint8_t *p = ptr(a, n); touch(&dc, a, 0, &dmiss); return n == 1 ? (u)(int8_t)*p : n == 2 ? (u)(int16_t)(p[0] << 8 | p[1]) : (u)p[0] << 24 | p[1] << 16 | p[2] << 8 | p[3]; }
static void S(u a, int n, u v) { uint8_t *p = ptr(a, n); touch(&dc, a, 1, &dmiss); while (n--) { p[n] = v; v >>= 8; } }
static u F(void) { uint8_t *p = ptr(pc, 2); touch(&ic, pc, 0, &imiss); pc += 2; return p[0] << 8 | p[1]; }
static void step(void);
#ifdef PROF
static uint64_t prof[SIZE/2];
#endif
static void go(u to, int slot) { cyc += slot ? 1 : 2; if (slot) step(); pc = to; }
static void step(void)
{
    u at = pc, o = F(), n = o >> 8 & 15, m = o >> 4 & 15, d = o & 15, i = o & 255, x; s i8 = (int8_t)i; int was = ld; ld = -1; ins++; cyc++;
    if (was >= 0 && ((s)n == was || (s)m == was)) cyc++;
#define SZ (1 << (o & 3))
    switch (o >> 12) {
    case 0:
        if ((o & 0xf) >= 4 && (o & 0xf) <= 6) { S(r[0] + r[n], SZ, r[m]); return; }
        if (d == 7) { macl = r[n] * r[m]; cyc++; return; }
        if (d >= 12 && d <= 14) { r[n] = L(r[0] + r[m], SZ); ld = n; return; }
        if (d == 15) { int64_t q = (int64_t)(s)L(r[n], 4); r[n] += 4; q *= (s)L(r[m], 4); r[m] += 4; q += (int64_t)((uint64_t)mach << 32 | macl); mach = q >> 32; macl = q; cyc += 3; return; }
        if (d == 0) { x = F(); r[n] = (u)((s)(m << 28) >> 12 | (s)x); if (!(m & 8)) r[n] = m << 16 | x; return; }
        if (d == 1) { x = F(); r[n] = (u)((s)((m << 16 | x) << 12) >> 4); return; }
        switch (i) {
        case 0x02: r[n] = T; return; case 0x03: x = at + 4 + r[n]; pr = at + 4; go(x, 1); return; case 0x23: x = at + 4 + r[n]; go(x, 1); return;
        case 0x0a: r[n] = mach; return; case 0x1a: r[n] = macl; return; case 0x2a: r[n] = pr; return; case 0x29: r[n] = T; return; case 0x39: r[n] = !T; return;
        case 0x08: T = 0; return; case 0x18: T = 1; return; case 0x28: mach = macl = 0; return; case 0x09: return; case 0x19: Q = Mb = T = 0; return; case 0x68: T = !T; return;
        case 0x0b: go(pr, 1); return; case 0x6b: go(pr, 0); return; case 0x7b: r[0] = r[n]; go(pr, 0); return; }
        break;
    case 1: S(r[n] + 4 * d, 4, r[m]); return;
    case 2: switch (d) {
        case 0: case 1: case 2: S(r[n], SZ, r[m]); return; case 4: case 5: case 6: x = r[m]; r[n] -= SZ; S(r[n], SZ, x); return;
        case 7: Q = r[n] >> 31; Mb = r[m] >> 31; T = Q ^ Mb; return; case 8: T = !(r[n] & r[m]); return; case 9: r[n] &= r[m]; return; case 10: r[n] ^= r[m]; return; case 11: r[n] |= r[m]; return;
        case 12: x = r[n] ^ r[m]; T = !(x & 0xff) || !(x & 0xff00) || !(x & 0xff0000) || !(x & 0xff000000); return;
        case 13: r[n] = r[m] << 16 | r[n] >> 16; return; case 14: macl = (uint16_t)r[n] * (u)(uint16_t)r[m]; return; case 15: macl = (int16_t)r[n] * (int16_t)r[m]; return; } break;
    case 3: switch (d) {
        case 0: T = r[n] == r[m]; return; case 2: T = r[n] >= r[m]; return; case 3: T = (s)r[n] >= (s)r[m]; return; case 6: T = r[n] > r[m]; return; case 7: T = (s)r[n] > (s)r[m]; return;
        case 5: { uint64_t q = (uint64_t)r[n] * r[m]; mach = q >> 32; macl = q; cyc++; return; } case 13: { int64_t q = (int64_t)(s)r[n] * (s)r[m]; mach = q >> 32; macl = q; cyc++; return; }
        case 8: r[n] -= r[m]; return; case 12: r[n] += r[m]; return;
        case 10: x = r[n]; r[n] = x - r[m] - T; T = (uint64_t)r[m] + T > x; return; case 14: { uint64_t q = (uint64_t)r[n] + r[m] + T; r[n] = q; T = q >> 32; return; }
        case 4: { u oq = Q, a; Q = r[n] >> 31; r[n] = r[n] << 1 | T; a = r[n]; if (oq == Mb) { r[n] -= r[m]; x = r[n] > a; } else { r[n] += r[m]; x = r[n] < a; } Q = Q ^ Mb ^ x; T = Q == Mb; return; }
        case 1: { u w = F(), op = w >> 12, D = w & 4095; switch (op) { case 0: case 1: case 2: S(r[n] + (D << op), 1 << op, r[m]); return; case 4: case 5: case 6: op -= 4; r[n] = L(r[m] + (D << op), 1 << op); ld = n; return;
            case 8: r[n] = (uint8_t)L(r[m] + D, 1); ld = n; return; case 9: r[n] = (uint16_t)L(r[m] + 2 * D, 2); ld = n; return; } break; }
        case 9: { u w = F(), op = w >> 12, D = w & 4095, a = r[n] + D, b = 1u << m; u v; if (m > 7) break; v = L(a, 1); if (op == 0) S(a, 1, v & ~b); else if (op == 1) S(a, 1, v | b); else if (op == 2) S(a, 1, T ? v | b : v & ~b); else if (op == 3) T = !!(v & b); else break; cyc += 2; return; }
        } break;
    case 4:
        if (d == 12) { x = r[m]; r[n] = (s)x >= 0 ? r[n] << (x & 31) : (x & 31) ? (u)((s)r[n] >> (32 - (x & 31))) : (u)((s)r[n] >> 31); return; }
        if (d == 13) { x = r[m]; r[n] = (s)x >= 0 ? r[n] << (x & 31) : (x & 31) ? r[n] >> (32 - (x & 31)) : 0; return; }
        if (d == 15) { int32_t a = (int16_t)L(r[n], 2); r[n] += 2; a *= (int16_t)L(r[m], 2); r[m] += 2; int64_t q = (int64_t)((uint64_t)mach << 32 | macl) + a; mach = q >> 32; macl = q; cyc += 2; return; }
        switch (i) {
        case 0x00: case 0x20: T = r[n] >> 31; r[n] <<= 1; return; case 0x01: T = r[n] & 1; r[n] >>= 1; return; case 0x21: T = r[n] & 1; r[n] = (s)r[n] >> 1; return;
        case 0x04: T = r[n] >> 31; r[n] = r[n] << 1 | T; return; case 0x05: T = r[n] & 1; r[n] = r[n] >> 1 | T << 31; return; case 0x24: x = r[n] >> 31; r[n] = r[n] << 1 | T; T = x; return; case 0x25: x = r[n] & 1; r[n] = r[n] >> 1 | T << 31; T = x; return;
        case 0x08: r[n] <<= 2; return; case 0x18: r[n] <<= 8; return; case 0x28: r[n] <<= 16; return; case 0x09: r[n] >>= 2; return; case 0x19: r[n] >>= 8; return; case 0x29: r[n] >>= 16; return;
        case 0x10: T = !--r[n]; return; case 0x11: T = (s)r[n] >= 0; return; case 0x15: T = (s)r[n] > 0; return;
        case 0x0b: x = r[n]; pr = at + 4; go(x, 1); return; case 0x2b: x = r[n]; go(x, 1); return; case 0x4b: x = r[n]; pr = at + 2; go(x, 0); return;
        case 0x02: r[n] -= 4; S(r[n], 4, mach); return; case 0x12: r[n] -= 4; S(r[n], 4, macl); return; case 0x22: r[n] -= 4; S(r[n], 4, pr); return;
        case 0x06: mach = L(r[n], 4); r[n] += 4; return; case 0x16: macl = L(r[n], 4); r[n] += 4; return; case 0x26: pr = L(r[n], 4); r[n] += 4; return;
        case 0x0a: mach = r[n]; return; case 0x1a: macl = r[n]; return; case 0x2a: pr = r[n]; return;
        case 0x80: r[n] *= r[0]; cyc++; return; case 0x84: r[n] /= r[0]; cyc += 33; return; case 0x94: r[n] = (s)r[n] / (s)r[0]; cyc += 35; return;
        case 0xf1: for (int k = n; k <= 15; k++) if (k == 15 || 1) { u v = k == 15 ? pr : r[k]; (void)v; } break;
        case 0xf0: if (n == 15) { r[15] -= 4; S(r[15], 4, pr); cyc++; } for (int k = n == 15 ? 14 : (int)n; k >= 0; k--) { r[15] -= 4; S(r[15], 4, r[k]); cyc++; } return;
        case 0xf4: for (int k = 0; k <= (n == 15 ? 14 : (int)n); k++) { r[k] = L(r[15], 4); r[15] += 4; cyc++; } if (n == 15) { pr = L(r[15], 4); r[15] += 4; cyc++; } return;
        /* clips/clipu set the CS bit, never T */ case 0x91: if ((s)r[n] > 127) r[n] = 127; else if ((s)r[n] < -128) r[n] = -128; return; case 0x95: if ((s)r[n] > 32767) r[n] = 32767; else if ((s)r[n] < -32768) r[n] = -32768; return;
        case 0x81: if (r[n] > 255) r[n] = 255; return; case 0x85: if (r[n] > 65535) r[n] = 65535; return;
        case 0x8b: S(r[n], 1, r[0]); r[n]++; return; case 0x9b: S(r[n], 2, r[0]); r[n] += 2; return; case 0xab: S(r[n], 4, r[0]); r[n] += 4; return;
        case 0xcb: r[n]--; r[0] = L(r[n], 1); ld = 0; return; case 0xdb: r[n] -= 2; r[0] = L(r[n], 2); ld = 0; return; case 0xeb: r[n] -= 4; r[0] = L(r[n], 4); ld = 0; return;
        } break;
    case 5: r[n] = L(r[m] + 4 * d, 4); ld = n; return;
    case 6: switch (d) {
        case 0: case 1: case 2: r[n] = L(r[m], SZ); ld = n; return; case 3: r[n] = r[m]; return; case 4: case 5: case 6: x = L(r[m], SZ); if (n != m) r[m] += SZ; r[n] = x; ld = n; return;
        case 7: r[n] = ~r[m]; return; case 8: x = r[m]; r[n] = (x & 0xffff0000) | (x & 255) << 8 | (x >> 8 & 255); return; case 9: r[n] = r[m] << 16 | r[m] >> 16; return;
        case 10: x = r[m]; r[n] = 0 - x - T; T = !!(x | T); return; case 11: r[n] = 0 - r[m]; return; case 12: r[n] = (uint8_t)r[m]; return; case 13: r[n] = (uint16_t)r[m]; return; case 14: r[n] = (int8_t)r[m]; return; case 15: r[n] = (int16_t)r[m]; return; } break;
    case 7: r[n] += i8; return;
    case 8: switch (n) {
        case 0: S(r[m] + d, 1, r[0]); return; case 1: S(r[m] + 2 * d, 2, r[0]); return; case 4: r[0] = L(r[m] + d, 1); ld = 0; return; case 5: r[0] = L(r[m] + 2 * d, 2); ld = 0; return;
        case 6: case 7: if (n == 7 && 0) break; if (n == 6) { r[m] &= ~(1u << (d & 7)); if (d & 8) r[m] |= 1u << (d & 7); } else { if (d & 8) T = r[m] >> (d & 7) & 1; else { r[m] &= ~(1u << (d & 7)); r[m] |= T << (d & 7); } } return;
        case 8: T = (s)r[0] == i8; return; case 9: if (T) go(at + 4 + 2 * i8, 0); return; case 11: if (!T) go(at + 4 + 2 * i8, 0); return; case 13: if (T) go(at + 4 + 2 * i8, 1); return; case 15: if (!T) go(at + 4 + 2 * i8, 1); return; } break;
    case 9: r[n] = L(at + 4 + 2 * i, 2); ld = n; return; case 13: r[n] = L((at & ~3u) + 4 + 4 * i, 4); ld = n; return;
    case 10: go(at + 4 + 2 * ((s)(o << 20) >> 20), 1); return; case 11: pr = at + 4; go(at + 4 + 2 * ((s)(o << 20) >> 20), 1); return;
    case 12: switch (n) { case 7: r[0] = (at & ~3u) + 4 + 4 * i; return; case 8: T = !(r[0] & i); return; case 9: r[0] &= i; return; case 10: r[0] ^= i; return; case 11: r[0] |= i; return; } break;
    case 14: r[n] = i8; return;
    }
    fprintf(stderr, "unknown instruction %04x at %x\n", o, at); exit(2);
}
static u low;
static uint64_t call(u f, u a, u b)
{
    uint64_t c = cyc; static int calls; if (calls++ % 4 == 0) { memset(&ic, 0, sizeof ic); memset(&dc, 0, sizeof dc); }
    r[4] = a; r[5] = b; r[15] = BASE + SIZE - 64; pr = 0xfffffffe; pc = f; while (pc != 0xfffffffe) {
#ifdef PROF
        u q = pc; uint64_t c0 = cyc; step(); prof[(q - BASE) / 2] += cyc - c0;
#else
        step();
#endif
        if (r[15] < low) low = r[15]; } return cyc - c;
}
#define STK 0
int main(int c, char **v)
{
    if (c < 10) return 1;
    FILE *f = fopen(v[1], "rb"); size_t z = fread(M, 1, SIZE, f); fclose(f); low = ~0u;
    u init = strtoul(v[2], 0, 16), push = strtoul(v[3], 0, 16), pull = strtoul(v[4], 0, 16), st = strtoul(v[5], 0, 16), buf = BASE + SIZE - 8192; int hops = atoi(v[9]); if (c > 10) fill = atoi(v[10]);
    FILE *i = fopen(v[7], "rb"), *o = fopen(v[8], "wb"); int16_t b[2 * HOP]; int n = 0; uint64_t t = 0, tp = 0, worst = 0, w1 = 0, w2 = 0, last8[8] = { 0 }, w8 = 0; double late = 0, most = 0;                     /* how far the work falls behind real time: the output buffer it needs */
    call(init, st, (u)atoi(v[6])); cyc = ins = imiss = dmiss = wb = 0;
    for (int h = 0; h < hops; h++) {
        uint8_t *P = ptr(st + 8, 4); int p = P[0] << 24 | P[1] << 16 | P[2] << 8 | P[3]; uint64_t k = 0;
        while (n < p / HOP + 33) { if (fread(b, 4, HOP, i) < HOP) goto end; for (int j = 0; j < 2 * HOP; j++) { ptr(buf, 2)[2 * j] = b[j] >> 8; ptr(buf, 2)[2 * j + 1] = b[j]; } uint64_t q = call(push, st, buf); n++; k += q; tp += q; if (q > w1) w1 = q; }
        uint64_t q = call(pull, st, buf); k += q; if (q > w2) w2 = q; for (int j = 0; j < 2 * HOP; j++) b[j] = ptr(buf, 2)[2 * j] << 8 | ptr(buf, 2)[2 * j + 1]; fwrite(b, 4, HOP, o);
        if (h > 0) { t += k; if (k > worst) worst = k; last8[h & 3] = k; uint64_t e = 0; for (int j = 0; j < 4; j++) e += last8[j]; if (e > w8) w8 = e; late += (double)k - HOP / 44100. * 200e6; if (late < 0) late = 0; if (late > most) most = late; } else tp = 0, ins = imiss = dmiss = wb = 0, cyc = 0, worst = w1 = 0;
    }
end:; double B = HOP / 44100. * 200e6; printf("average %.1f%% of 200 MHz (input side %.1f%%), worst 11.6 ms %.1f%%, buffer needed %.1f ms, longest push %.2f ms, longest pull %.2f ms | per hop: %.0f instructions, %.0f code misses, %.0f data misses, %.0f write-backs | image %zu bytes, stack %u\n",
        100. * t / (hops - 1) / B, 100. * tp / (hops - 1) / B, 100. * w8 / 4 / B, most / 200e3, w1 / 200e3, w2 / 200e3, (double)ins / hops, (double)imiss / hops, (double)dmiss / hops, (double)wb / hops, z, BASE + SIZE - 64 - low);
#ifdef PROF
    for (u j = 0; j < SIZE / 2; j++) if (prof[j]) fprintf(stderr, "%x %.1f\n", BASE + 2 * j, (double)prof[j] / hops);
#endif
    fclose(o); return 0;
}
