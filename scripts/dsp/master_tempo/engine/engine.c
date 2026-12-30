/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Master Tempo, complete version in integer C (round 14 of ../pinned as one streaming program).
 *
 * The source is a ring the engine may read anywhere in: about 3 s ahead of what is being played, a little behind it.
 *  push()  takes 128 frames, looks for hits, splits off the bass and measures how steady the sound is.
 *  pull()  gives 128 frames. Above 350 Hz the source is played as it is, moved by a few well placed joins; every hit sits exactly in its place.
 *          The bass runs through a phase vocoder at 1/16 rate. Passages of voices and held notes run 350 Hz - 7 kHz through a vocoder at half rate.
 * A vocoder that has to start afresh at a hit gets the source itself as its next frames, so the clock of its frames never changes. */
#include "tab.h"
enum { HOP = 128, XB = 18, XM = (1 << XB) - 1, LB = 14, LM = (1 << LB) - 1, HB = 11, HM = (1 << HB) - 1, MM = (1 << 17) - 1, G25 = 110, G10 = 441, V25 = 1102, SRr = 44100, DLY = 64, AHEAD = 120000 };
enum { FL = 1, FM = 2, FT = 4, SL = 8, SM = 16, ST = 32, CO = 64, ED = 128, DONE = 256 };
#define MH(a,b) ((int32_t)(((int64_t)(a) * (b)) >> 32))
#ifndef DBG
#define DBG(...)
#endif
#ifndef LIM
#define LIM (36333 * 8)       /* 1 dB over what comes out: the last bit is rounded off, not turned down */
#endif
#ifndef LK
#define LK 2                  /* blocks; output delay is 59 + LK * 128 = 315 samples */
#endif
#ifndef LREL
#define LREL 4
#endif
#ifndef VMAX
#define VMAX 81920            /* above +25 % voices are left to the joins: the vocoder would cost too much there */
#endif
#ifndef STEER
#define STEER 317000000      /* most a phase may lean in one bass frame: 0.46 rad */
#endif
#define KNEE 28547
#ifndef STEERL
#define STEERL (STEER / 7)
#endif
#define NOV 0x7fffffff
#define YD 59
#define TOPB 254
#define BSH 4
#ifndef VTHR
#define VTHR 140
#endif
#define ABS(a) ((a) < 0 ? -(a) : (a))
#define MIN(a,b) ((a) < (b) ? (a) : (b))
#define MAX(a,b) ((a) > (b) ? (a) : (b))
typedef struct { int32_t t, o, fl; int32_t voice; } Pin;                                                   /* source time, output time, what it is; voice: 1 = a voice passage starts here */
typedef struct { int32_t o, s, w, r; } Item;                                                               /* at output time o go on from source place s, fading over w, table row r */
typedef struct { int lg, H; int32_t gn, c, sp[2], s[2], F, pt[2], po[2]; int32_t *A[4], *ol; const int32_t *src; int sm, sst; int cur, live, fresh; int32_t *Rr, *Ri; int32_t *B; } V;   /* a vocoder */
typedef struct { uint32_t e[256], post, pre, pk; uint16_t nov[256]; int k, hold, W; } Det;
typedef struct { int n, na, p, o; uint32_t rate, inv; int32_t lastnew;
    /* source side */
    int16_t mono[HOP + 96], sl[HOP + 96], sr[HOP + 96]; int32_t raw[2][64]; int w16, m8w; int32_t bz[2][2]; Det d[3]; int16_t m8[512]; uint8_t mg[16][104]; int fr; uint32_t cs[512], cr[512]; int32_t ea; uint32_t eacc; int en;
    Pin pin[256]; int np, nsec; int secs;
    /* joins */
    Item q[16]; int qr, qw; int pj; int32_t po, ps, D, A, lo, hi; int nj, ij, st, pinned; int32_t c0, c1, l0, l1, step; int32_t bv, bc, bl, c, late, joins, work;
    int32_t cs_, os_; Item cur, old; int fade;
    /* limiter and mix */
    int32_t dl[2][256], dn2[2][1024], wmix, gain, lg[8], lm[8], hold, ln; int32_t dn[2][64], vd[2][64]; int16_t dq[2][96]; int hw;
    V v, b; uint16_t pk[257]; int32_t P[257], Rr[257], Ri[257], bRr[129], bRi[129]; int mode; int vst; int nR, nC;
    int32_t A_[4][1024], Bb[1024], bA[4][512], ov[2][1024], ob[2][512], hr[2][HM + 1], lr[2][LM + 1]; int hrw;
    int16_t hm[MM / 2 + 1]; int16_t x[2 * (XM + 1)]; } S;
/* ---------------------------------------------------------------- arithmetic */
#ifdef __sh__
static inline int32_t dot(const int16_t *a, const int16_t *b, int n)                                       /* n a multiple of 4 */
{ int32_t v; n >>= 2; __asm__ volatile("clrmac\n1:\tmac.w @%1+,@%2+\n\tmac.w @%1+,@%2+\n\tmac.w @%1+,@%2+\n\tdt %3\n\tbf/s 1b\n\tmac.w @%1+,@%2+\n\tsts macl,%0" : "=r"(v), "+r"(a), "+r"(b), "+r"(n) : : "macl", "mach", "t", "memory"); return v; }
#else
static inline int32_t dot(const int16_t *a, const int16_t *b, int n) { int32_t v = 0; for (int i = 0; i < n; i++) v += a[i] * b[i]; return v; }
#endif
static inline int nlz(uint32_t x) { int n = 0; if (!(x >> 16)) { n = 16; x <<= 16; } if (!(x >> 24)) { n += 8; x <<= 8; } if (!(x >> 28)) { n += 4; x <<= 4; } while (n < 32 && !(x >> 31)) { n++; x <<= 1; } return n; }
static int lg2(uint32_t x) { if (!x) return 0; int n = nlz(x); return (31 - n) * 256 + LOG[(x << n << 1) >> 24]; }       /* 256 for each doubling */
/* input already in bit-reversed order; forward is 1/n, inverse is 1 */
static void r4f(int32_t *x, int l, int cnt, const int32_t *t, int ts)
{
    for (int k = 0; k < l; k++) {
        const int32_t *a1 = t + 2 * k * ts, *a2 = t + 4 * k * ts, *a3 = t + 6 * k * ts; int32_t c1 = a1[0], s1 = a1[1], c2 = a2[0], s2 = a2[1], c3 = a3[0], s3 = a3[1]; 
        int32_t *q = x + 2 * k; for (int c = 0; c < cnt; c++, q += 8 * l) {
            int32_t *p1 = q + 2 * l, *p2 = p1 + 2 * l, *p3 = p2 + 2 * l, ar = q[0] >> 2, ai = q[1] >> 2, u, v; u = p1[0]; v = p1[1]; int32_t br = (MH(u, c2) - MH(v, s2)) >> 1, bi = (MH(u, s2) + MH(v, c2)) >> 1;
            int32_t Ar = ar + br, Ai = ai + bi, Br = ar - br, Bi = ai - bi; u = p2[0]; v = p2[1]; int32_t cr = (MH(u, c1) - MH(v, s1)) >> 1, ci = (MH(u, s1) + MH(v, c1)) >> 1; u = p3[0]; v = p3[1]; int32_t dr = (MH(u, c3) - MH(v, s3)) >> 1, di = (MH(u, s3) + MH(v, c3)) >> 1;
            int32_t Cr = cr + dr, Ci = ci + di, Dr = cr - dr, Di = ci - di; 
            q[0] = Ar + Cr; q[1] = Ai + Ci; p2[0] = Ar - Cr; p2[1] = Ai - Ci; p1[0] = Br + Di; p1[1] = Bi - Dr; p3[0] = Br - Di; p3[1] = Bi + Dr; } }
}
static void fwd(int32_t *x, int lg)
{
    int n = 1 << lg; for (int32_t *b = x, *e = x + 2 * n; b < e; b += 512) {                                /* 256 points at a time, so they stay in the cache */
        for (int32_t *q = b; q < b + 512; q += 8) { int32_t a = (q[0] >> 2) + (q[2] >> 2), c = (q[1] >> 2) + (q[3] >> 2), d = (q[0] >> 2) - (q[2] >> 2), f = (q[1] >> 2) - (q[3] >> 2), g = (q[4] >> 2) + (q[6] >> 2), h = (q[5] >> 2) + (q[7] >> 2), k = (q[4] >> 2) - (q[6] >> 2), l = (q[5] >> 2) - (q[7] >> 2); 
            q[0] = a + g; q[1] = c + h; q[4] = a - g; q[5] = c - h; q[2] = d + l; q[3] = f - k; q[6] = d - l; q[7] = f + k; }
        r4f(b, 4, 16, TW, 64); r4f(b, 16, 4, TW, 16); r4f(b, 64, 1, TW, 4); }
    if (lg == 9) { const int32_t *t = TW; int32_t *y = x + 512; for (int k = 0; k < 256; k++, t += 4, x += 2, y += 2) { int32_t u = y[0], v = y[1], a = MH(u, t[0]) - MH(v, t[1]), b = MH(u, t[1]) + MH(v, t[0]), c = x[0] >> 1, d = x[1] >> 1; x[0] = c + a; x[1] = d + b; y[0] = c - a; y[1] = d - b; } }
}
static void r4i(int32_t *x, int l, int cnt, const int32_t *t, int ts)
{
    for (int k = 0; k < l; k++) {
        const int32_t *a1 = t + 2 * k * ts, *a2 = t + 4 * k * ts, *a3 = t + 6 * k * ts; int32_t c1 = a1[0], s1 = -a1[1], c2 = a2[0], s2 = -a2[1], c3 = a3[0], s3 = -a3[1];
        int32_t *q = x + 2 * k; for (int c = 0; c < cnt; c++, q += 8 * l) {
            int32_t *p1 = q + 2 * l, *p2 = p1 + 2 * l, *p3 = p2 + 2 * l, ar = q[0], ai = q[1], u, v; u = p1[0]; v = p1[1]; int32_t br = (MH(u, c2) - MH(v, s2)) * 2, bi = (MH(u, s2) + MH(v, c2)) * 2;
            int32_t Ar = ar + br, Ai = ai + bi, Br = ar - br, Bi = ai - bi; u = p2[0]; v = p2[1]; int32_t cr = (MH(u, c1) - MH(v, s1)) * 2, ci = (MH(u, s1) + MH(v, c1)) * 2; u = p3[0]; v = p3[1]; int32_t dr = (MH(u, c3) - MH(v, s3)) * 2, di = (MH(u, s3) + MH(v, c3)) * 2;
            int32_t Cr = cr + dr, Ci = ci + di, Dr = dr - cr, Di = di - ci;
            q[0] = Ar + Cr; q[1] = Ai + Ci; p2[0] = Ar - Cr; p2[1] = Ai - Ci; p1[0] = Br + Di; p1[1] = Bi - Dr; p3[0] = Br - Di; p3[1] = Bi + Dr; } }
}
static void bwd(int32_t *x, int lg)
{
    int n = 1 << lg; for (int32_t *b = x, *e = x + 2 * n; b < e; b += 512) {
        for (int32_t *q = b; q < b + 512; q += 8) { int32_t a = q[0] + q[2], c = q[1] + q[3], d = q[0] - q[2], f = q[1] - q[3], g = q[4] + q[6], h = q[5] + q[7], k = q[6] - q[4], l = q[7] - q[5];
            q[0] = a + g; q[1] = c + h; q[4] = a - g; q[5] = c - h; q[2] = d + l; q[3] = f - k; q[6] = d - l; q[7] = f + k; }
        r4i(b, 4, 16, TW, 64); r4i(b, 16, 4, TW, 16); r4i(b, 64, 1, TW, 4); }
    if (lg == 9) { const int32_t *t = TW; int32_t *y = x + 512; for (int k = 0; k < 256; k++, t += 4, x += 2, y += 2) { int32_t u = y[0], v = y[1], a = (MH(u, t[0]) + MH(v, t[1])) * 2, b = (MH(v, t[0]) - MH(u, t[1])) * 2, c = x[0], d = x[1]; x[0] = c + a; x[1] = d + b; y[0] = c - a; y[1] = d - b; } }
}
static void norm(int32_t *a, int32_t *b)                                                                   /* a + jb to length 2^29 */
{
    uint32_t m = (uint32_t)ABS(*a) | (uint32_t)ABS(*b); if (!m) { *a = 1 << 29; *b = 0; return; }
    int s = nlz(m) - 2; int32_t x = s >= 0 ? *a << s : *a >> -s, y = s >= 0 ? *b << s : *b >> -s; uint32_t e = (uint32_t)MH(x, x) + (uint32_t)MH(y, y);
    int k = e >= 1u << 28 ? 0 : e >= 1u << 26 ? 1 : 2; e <<= 2 * k; int32_t g = ISQ[(e >> 20) & 1023]; *a = MH(x << k, g); *b = MH(y << k, g);
}
static uint32_t ang(int32_t x, int32_t y)                                                                  /* angle, 2^32 = one turn */
{
    uint32_t a = 0; if (y < 0) { x = -x; y = -y; a = 1u << 31; } if (x < 0) { int32_t t = x; x = y; y = -t; a += 1u << 30; }
    int f = y > x; if (f) { int32_t t = x; x = y; y = t; } if (!x) return a; int n = nlz(x) - 1; if (n < 0) n = 0; uint32_t q = ((uint32_t)y << n) / (((uint32_t)x << n) >> 16 | 1);
    if (q > 65535) q = 65535; int k = q >> 6; uint32_t v = ATN[k] + (((ATN[k+1] - ATN[k]) * (q & 63)) >> 6); return f ? a + (1u << 30) - v : a + v;
}
static void turn(uint32_t p, int32_t *c, int32_t *d) { p += 1u << 11; int k = p >> 22, f = (p >> 12) & 1023; *c = SC[k + 256] + (((SC[k + 257] - SC[k + 256]) >> 10) * f); *d = SC[k] + (((SC[k + 1] - SC[k]) >> 10) * f); }
static inline int32_t mag(int32_t a, int32_t b) { a = ABS(a); b = ABS(b); if (a < b) { int32_t t = a; a = b; b = t; } return a + (b >> 2) + (b >> 3); }
static inline void four(const int32_t *a, const int32_t *b, int32_t *o) { int32_t m = ABS(a[0]) | ABS(a[1]) | ABS(b[0]) | ABS(b[1]); int n = m ? nlz(m) - 2 : 0; if (n < 0) n = 0; o[0] = a[0] << n; o[1] = a[1] << n; o[2] = b[0] << n; o[3] = b[1] << n; }
/* ---------------------------------------------------------------- source side */
static int32_t outtime(S *s, int32_t t) { return (int32_t)(((uint64_t)(uint32_t)t * s->inv) >> 24); }
/* the source without its bass, 16 bit scaled by 8, both channels */
static void high(S *s, int32_t at, int n, int32_t *l, int32_t *r)
{
    while (n > 0) { int f = at & 15, k = at >> 4, m = MIN(16 - f, n); const int32_t *p = UP16 + 4 * f, *L = s->lr[0], *R = s->lr[1]; int32_t l0 = L[(k-1)&LM], l1 = L[k&LM], l2 = L[(k+1)&LM], l3 = L[(k+2)&LM], r0 = R[(k-1)&LM], r1 = R[k&LM], r2 = R[(k+1)&LM], r3 = R[(k+2)&LM]; const int16_t *x = s->x + 2 * (at & XM);
        for (int i = 0; i < m; i++, p += 4, x += 2) { *l++ = x[0] * 8 - ((MH(l0, p[0]) + MH(l1, p[1]) + MH(l2, p[2]) + MH(l3, p[3])) >> 6); *r++ = x[1] * 8 - ((MH(r0, p[0]) + MH(r1, p[1]) + MH(r2, p[2]) + MH(r3, p[3])) >> 6); }
        at += m; n -= m; }
}
static void addpin(S *s, int32_t t, int fl)
{
    int i = s->np; while (i > 0 && s->pin[(i-1)&255].t > t) i--;                                             /* bands report at slightly different times: keep the list in order */
    if (i > 0 && t - s->pin[(i-1)&255].t < 882) { s->pin[(i-1)&255].fl |= fl; return; }
    if (i < s->np && s->pin[i&255].t - t < 882) { Pin *p = &s->pin[i&255]; p->t = t; p->o = outtime(s, t); p->fl |= fl; return; }
    for (int j = s->np; j > i; j--) s->pin[j&255] = s->pin[(j-1)&255];
    s->pin[i&255] = (Pin){ t, outtime(s, t), fl, 0 }; s->np++;
}
static void det(S *s, int b, uint32_t e)                                                                    /* one step of 32 samples; e = mean square / 16 */
{
    static const int W[3] = { 12, 8, 6 }, TH[3] = { 425, 425, 340 }, SG[3] = { 1106, 1106, 1276 }; static const uint32_t REL[3] = { 5243, 4588, 2621 };
    Det *d = &s->d[b]; int k = d->k++, w = W[b]; d->e[k & 255] = e; d->post += e; if (k >= w) { d->post -= d->e[(k - w) & 255]; d->pre += d->e[(k - w) & 255]; } if (k >= w + 32) d->pre -= d->e[(k - w - 32) & 255];
    if (k < w) return; int j = k - w + 1; uint32_t po = d->post / w; d->pk -= d->pk / 1333 + (d->pk > 0); if (po > d->pk) d->pk = po;
    int v = lg2(po + 7) - lg2(d->pre / 32 + 7); if (v < 0 || po < (uint32_t)(((uint64_t)d->pk * REL[b]) >> 16)) v = 0; d->nov[j & 255] = v | (b == 2 && po >= (uint32_t)(((uint64_t)d->pk * 3932) >> 16) ? 32768 : 0);
    int i = j - 9; if (i < 8 || i < d->hold) return; int q = d->nov[i & 255] & 32767; if (q <= TH[b]) return; for (int m = i - 6; m < i + 10; m++) if ((d->nov[m & 255] & 32767) > q) return;
    d->hold = i + 55; addpin(s, i * 32 - (b == 2 ? 16 : b ? 40 : 32), (b == 0 ? FL : b == 1 ? FM : FT) | (q >= SG[b] ? (b == 0 ? SL : b == 1 ? SM : ST) : 0) | (b == 2 && q >= 595 && d->nov[i & 255] & 32768 ? CO : 0));
}
static int32_t biq(int32_t *z, const int32_t *c, int32_t x) { int32_t y = (MH(x, c[0]) + z[0]) << 3; z[0] = MH(x, c[1]) - MH(y, c[3]) + z[1]; z[1] = MH(x, c[2]) - MH(y, c[4]); return y; }
static int med(uint8_t *v, int n) { for (int i = 1; i < n; i++) { uint8_t x = v[i]; int j = i; for (; j > 0 && v[j-1] > x; j--) v[j] = v[j-1]; v[j] = x; } return v[n/2]; }
static void steady(S *s)                                                                                    /* every 1024 samples: how much of 0.35 - 2.5 kHz is held notes, how much is hits and noise */
{
    int32_t *A = s->Bb; static int32_t T[512]; (void)A; for (int i = 0; i < 256; i++) { int32_t *a = T + 2 * REV8[i]; a[0] = MH(s->m8[(s->m8w - 256 + i) & 511] << 14, WIN8[i]); a[1] = 0; } fwd(T, 8);
    int f = s->fr++; uint8_t *m = s->mg[f & 15]; for (int k = 0; k < 104; k++) { int32_t v = mag(T[2*k+28], T[2*k+29]); int l = lg2(v) >> 4; m[k] = MAX(0, MIN(255, l - 160)); }
    if (f < 8) { s->cs[f & 511] = s->cr[f & 511] = 0; return; }
    uint8_t *c = s->mg[(f - 4) & 15], w[17], win[9]; for (int i = 0; i < 17; i++) w[i] = c[i]; med(w, 17); uint32_t es = 0, er = 0;
    for (int k = 8; k < 96; k++) { if (k > 8) { uint8_t o = c[k-9], n = c[k+8]; int j = 0; while (w[j] != o) j++; while (j < 16 && w[j+1] < n) { w[j] = w[j+1]; j++; } while (j > 0 && w[j-1] > n) { w[j] = w[j-1]; j--; } w[j] = n; }
        for (int i = 0; i < 9; i++) win[i] = s->mg[(f - i) & 15][k]; int a = med(win, 9), b = w[8], d = MAX(-64, MIN(64, (a - b))); int g = MASK[d + 64], v = c[k]; uint32_t p = v < 32 ? 0 : (v & 15) + 16; int sh = v >> 4; p = p * p; sh = 2 * sh - 22; p = sh >= 0 ? p << MIN(sh, 12) : p >> MIN(-sh, 31);  /* energy from the logarithm, coarse */
        es += (p * g >> 8) * g >> 8; er += (p * (255 - g) >> 8) * (255 - g) >> 8; }
    s->cs[(f - 4) & 511] = es; s->cr[(f - 4) & 511] = er;                                                    /* frame f-4 is centred at 1024*(f-4+1) - 1024 */
}
static int voiced(S *s, int32_t a, int32_t b)                                                               /* mean share of held notes between two places, 0..255 */
{
    int i = a / 1024 + 1, e = b / 1024, n = 0; uint32_t v = 0; if (i < 8) i = 8; int j = 0; while (j < s->np && s->pin[j&255].t < a) j++;
    while (i < e) { int32_t pe = j < s->np && s->pin[j&255].t < b ? s->pin[j&255].t : b; int q = MAX(i + 1, MIN(e, pe / 1024 + 1)); uint64_t x = 0, y = 0; for (int k = i; k < q; k++) { x += s->cs[k & 511]; y += s->cr[k & 511]; } while (x + y > 0xffffff) { x >>= 1; y >>= 1; }
        v += (q - i) * ((uint32_t)x * 255 / ((uint32_t)(x + y) + 1)); n += q - i; i = q; j++; }
    return n ? v / n : 0;
}
void planned_init(S *s, int32_t rate)
{
    for (uint32_t i = 0; i < sizeof *s / 4; i++) ((int32_t *)s)[i] = 0; s->rate = 65536 + rate; s->inv = (uint32_t)(((uint64_t)1 << 40) / s->rate); for (int i = 0; i < 4; i++) { s->v.A[i] = s->A_[i]; s->b.A[i] = s->bA[i]; }
    s->v.lg = 9; s->v.H = 128; s->v.F = 17; s->v.ol = s->ov[0]; s->v.src = s->hr[0]; s->v.sm = HM; s->v.Rr = s->Rr; s->v.Ri = s->Ri; s->b.lg = 8; s->b.H = 64; s->b.F = 22; s->b.ol = s->ob[0]; s->b.src = s->lr[0]; s->b.sm = LM; s->b.Rr = s->bRr; s->b.Ri = s->bRi; s->b.B = s->v.B = s->Bb;
    s->pin[0] = (Pin){ 0, 0, FL | FM | FT | SL | SM | ST, 0 }; s->np = 1; s->p = AHEAD; s->gain = 32768; s->pj = -1; s->hrw = -1; s->b.live = 1; s->b.c = 0; s->b.fresh = 1; s->mode = 0;
}
void planned_push(S *s, const int16_t *in)
{
    int t0 = s->n * HOP; int16_t *m = s->mono, *l = s->sl, *r = s->sr; for (int i = 0; i < 96; i++) { m[i] = m[i + HOP]; l[i] = l[i + HOP]; r[i] = r[i + HOP]; } int16_t *x = s->x + 2 * (t0 & XM);
    for (int i = 0; i < HOP; i++) { int a = in[2*i], b = in[2*i+1]; x[2*i] = a; x[2*i+1] = b; l[96+i] = a; r[96+i] = b; m[96+i] = (a + b) >> 1; }
    for (int i = 0; i < HOP; i += 16) {                                                                     /* the bass: raw[k] sits at source time 16k - 16 */
        int k = s->w16++; int32_t L = 0; for (int c = 0; c < 2; c++) { int32_t *q = s->raw[c]; q[k & 63] = dot((c ? r : l) + i + 48, D16, 64) >> 3; int32_t v = MH(q[(k-24)&63], C350[24]); for (int j = 0; j < 24; j++) v += MH(q[(k-j)&63] + q[(k-48+j)&63], C350[j]); s->lr[c][(k - 25) & LM] = v << 1; L += q[k & 63] >> 1; }
        int32_t y = biq(s->bz[0], BL, L) >> 12; s->eacc += (uint32_t)(y * y) >> 1; if (k & 1) { det(s, 0, s->eacc >> 4); s->eacc = 0; } }
    uint32_t e = 0; for (int i = 0; i < HOP; i += 8) { int32_t v = dot(m + i + 48 - 24 + 24, D8, 48) >> 12; s->m8[s->m8w & 511] = v >> 3; int32_t y = biq(s->bz[1], BM, v << 9) >> 12; e += (uint32_t)(y * y) >> 2; if ((i & 31) == 24) { det(s, 1, e >> 4); e = 0; } s->m8w++; }
    int16_t h[16]; for (int i = 0; i < HOP; i += 32) { for (int j = 0; j < 16; j++) h[j] = dot(m + 80 + i + 2 * j - 15, HP, 32) >> 15; uint32_t q = 0; for (int j = 0; j < 16; j++) q += (uint32_t)(h[j] * h[j]) >> 4; det(s, 2, q >> 4); }
    if ((s->n & 7) == 7) steady(s);
    s->n++; int32_t a = t0 - 512; if (a >= 0) { int16_t *hm = s->hm + ((a & MM) >> 1); const int16_t *q = s->x + 2 * (a & XM); for (int i = 0; i < HOP; i += 16) { const int32_t *p = UP16; int32_t w[4]; for (int j = 0; j < 4; j++) { int k = (((a + i) >> 4) - 1 + j) & LM; w[j] = (s->lr[0][k] >> 1) + (s->lr[1][k] >> 1); } int32_t w0 = w[0], w1 = w[1], w2 = w[2], w3 = w[3];
            for (int j = 0; j < 8; j++, p += 8, q += 4) *hm++ = (((q[0] + q[1]) << 2) - ((MH(w0, p[0]) + MH(w1, p[1]) + MH(w2, p[2]) + MH(w3, p[3])) >> 6)) >> 6; }}           /* mono without bass, every second sample, for the search */
}
/* ---------------------------------------------------------------- where voices are */
static void sections(S *s, int32_t upto)                                                                    /* decide at every strong hit whether a passage of voices or held notes follows */
{
    while (s->secs < s->np) { Pin *p = &s->pin[s->secs & 255]; if (p->t > upto) break; int prev = s->secs ? s->pin[(s->secs - 1) & 255].voice : 0;
        if (p->fl & (SL | SM | ST)) { int j = s->secs + 1; int32_t lim = MIN(s->n * HOP - 6144, p->t + 100000), e = lim; for (; j < s->np && s->pin[j&255].t < lim; j++) if (s->pin[j&255].fl & (SL | SM | ST)) { e = s->pin[j&255].t; break; }
            int vv = e - p->t > 26000 ? voiced(s, p->t, e) : -1; DBG(p->t, e, vv, p->fl); p->voice = s->rate <= VMAX && e - p->t > 52920 && vv > VTHR; if (p->voice != prev || p->voice) p->fl |= ED; }
        else p->voice = prev;
        s->secs++; }
}
static int invoice(S *s, int32_t c) { int j = s->np - 1; while (j > 0 && s->pin[j&255].o > c) j--; return s->pin[j&255].voice; }
/* ---------------------------------------------------------------- joins: planned well ahead, a little work in every block */
static int row(int32_t a, int32_t e, int32_t f) { int32_t r = a <= -(e + f) ? -10 : (int32_t)((int64_t)20 * a / (e + f + 1)); r = MAX(-6, MIN(10, r)); int32_t q = MIN(e, f) / (MAX(e, f) / 64 + 1) ; if (q < 16) r = 10 - (10 - r) * q / 16; return r + 6; }
static int like(S *s, int32_t a, int32_t b, int w)                                                          /* how alike two places are, as a row of the fade table */
{ int32_t v = 0, e = 0, f = 0; int32_t L[2][66], R[2][66]; for (int i = 0; i < w; i += 64) { int n = MIN(64, w - i); high(s, a + i, n, L[0], R[0]); high(s, b + i, n, L[1], R[1]); for (int j = 0; j < n; j++) { int p = (L[0][j] + R[0][j]) >> 8, q = (L[1][j] + R[1][j]) >> 8; v += p * q; e += p * p; f += q * q; } } return row(v, e, f); }
static inline int32_t score(int32_t v, int32_t e, int32_t f, int sh) { e >>= sh; f >>= sh; v >>= sh; return (v * 10 - 3 * ABS(e - f)) * 8192 / ((e + f) * 5 + 5) * 16; }   /* (2v - 0.6|e-f|) / (e+f); 131072 = the same sound */
static void put(S *s, int32_t o, int32_t src, int w, int r) { s->q[s->qw & 15] = (Item){ o, src, w, r }; s->qw++; }
static void piece(S *s)                                                                                     /* the stretch from here to the next hit, or 1 s of it */
{
    int j = s->pj + 1; int32_t oe, ae; s->pinned = j < s->np && s->pin[j&255].t - s->ps < 44100;
    if (s->pinned) { ae = s->pin[j&255].t - G25; oe = s->pin[j&255].o - G25; } else { oe = s->po + 33075; ae = (int32_t)(((int64_t)oe * s->rate) >> 16); }
    int32_t Ls = ae - s->ps, Lo = oe - s->po; s->D = Lo - Ls; s->A = s->ps; s->nj = ABS(s->D) > 8 ? (ABS(s->D) + 881) / 882 : 0; s->ij = 0; s->lo = s->ps + (s->fade ? MIN(V25, Ls * 2 / 5) : 0); s->hi = ae - 264 - 66; if (s->hi < s->lo + 8) s->nj = 0; s->cs_ = ae; s->os_ = oe; s->st = 1;
}
static void plan(S *s, int budget)
{
    if (s->st < 2 && (s->qw - s->qr > 12 || s->po > s->o + 22050)) return; if (s->st == 0) { piece(s); return; }
    if (s->st == 1) {
        if (s->ij >= s->nj) {                                                                               /* piece finished: on to the hit */
            if (s->pinned) { int32_t old = s->ps + (s->os_ - s->po); put(s, s->os_, s->cs_, 66, like(s, old, s->cs_, 66)); s->po = s->os_; s->ps = s->cs_; s->pj++; s->fade = 1; } else { s->ps += s->os_ - s->po; s->po = s->os_; s->fade = 0; }
            s->st = 0; return; }
        int k = s->nj - s->ij, fl = k == 1 && s->pinned ? 0 : invoice(s, s->po) ? 132 : 220; int32_t L = s->D / k, w = s->hi - s->lo, a = s->lo + (int32_t)((int64_t)w * s->ij / s->nj), b = s->lo + (int32_t)((int64_t)w * (s->ij + 1) / s->nj) - (s->D < 0 ? ABS(L) + fl : 0); a = MAX(a, s->ps + 264); if (s->D > 0) a = MAX(a, s->A + 353 + L + fl);
        a = MIN(a, s->hi); b = MAX(a + 1, MIN(b, s->hi)); s->c0 = a & ~1; s->c1 = b; s->l0 = L - fl; s->l1 = L + fl; s->step = 64; { int most = invoice(s, s->po) ? 8 : 40; while ((b - a) / s->step > most) s->step += 8; }                          /* under a voice only the hats above 7 kHz come from here: a quick look will do */
        s->c = s->c0; s->bv = -0x7fffffff; s->bc = s->c0; s->bl = L; s->st = 2; return; }
    if (s->st == 2) {                                                                                       /* rough look: every fourth sample, every fourth length */
        int16_t b4[(440 + 264) / 4 + 8], a4[72]; 
        for (int g = 0; g < budget && s->c < s->c1; g++, s->c += s->step) { int32_t c = s->c, z = c - s->l1; const int16_t *h = s->hm; int nl = (s->l1 - s->l0) / 4 + 1; z &= ~1; int nb = nl + 66; for (int i = 0; i < 66; i++) a4[i] = h[((c + 4 * i) & MM) >> 1]; a4[66] = a4[67] = 0; for (int i = 0; i < nb; i++) b4[i] = h[((z + 4 * i) & MM) >> 1];
            for (int i = 0; i < 72 - 66; i++) if (nb + i < (int)(sizeof b4 / 2)) b4[nb + i] = 0;
            int32_t e = dot(a4, a4, 68) , f = dot(b4, b4, 64) + b4[64] * b4[64] + b4[65] * b4[65]; s->work += nl * 66; int sh = 0; { int32_t g = dot(b4, b4, nb & ~3); g = MAX(g, e); if (g < 0) g = 0x7fffffff; while (g >> sh > 8191) sh++; }
            for (int i = 0; i < nl; i++) { int32_t v = dot(a4, b4 + i, 68), y = score(v, e, f, sh) - (nl - 1 - i) * 95; if (y > s->bv) { s->bv = y; s->bc = c; s->bl = c - (z + 4 * i); }
                f += b4[i + 66] * b4[i + 66] - b4[i] * b4[i]; } }
        if (s->c >= s->c1) { s->st = 3; s->c = -40; s->l0 = MAX(s->l0, s->bl - 3); s->l1 = MIN(s->l1, s->bl + 3); if (s->l1 < s->l0) s->l0 = s->l1 = s->bl; s->c0 = MAX(s->c0, s->bc - 40); s->c1 = MIN(MAX(s->c1, s->c0 + 1), s->bc + 41); s->bv = -0x7fffffff; }
        return; }
    if (s->st == 3) {                                                                                       /* fine look around the best place, every sample */
        static int32_t L[384], R[384]; static int16_t a[384], b[384]; int32_t c0 = s->c0, l1 = s->l1; int nc = (s->c1 - c0 + 7) / 8, nl = l1 - s->l0 + 1, na = (nc - 1) * 8 + 264, nb = na + nl; if (nc < 1) nc = 1, na = 264, nb = na + nl;
        high(s, c0, na, L, R); for (int i = 0; i < na; i++) a[i] = (L[i] + R[i]) >> 8; high(s, c0 - l1, nb, L, R); for (int i = 0; i < nb; i++) b[i] = (L[i] + R[i]) >> 8;
        for (int j = 0; j < nc; j++) { int32_t e = dot(a + 8*j, a + 8*j, 264), f = dot(b + 8*j, b + 8*j, 264), sh = 0; while (MAX(e, f) >> sh > 4095) sh++; for (int i = 0; i < nl; i++) { int32_t v = dot(a + 8*j, b + 8*j + i, 264), y = score(v, e, f, sh) - (nl - 1 - i) * 24; if (y > s->bv) { s->bv = y; s->bc = c0 + 8 * j; s->bl = l1 - i; } f += b[8*j + i + 264] * b[8*j + i + 264] - b[8*j + i] * b[8*j + i]; } }
        int32_t c = s->bc, ns = c - s->bl, o = s->po + c - s->ps; put(s, o, ns, 264, like(s, c, ns, 264)); s->D -= s->bl; s->po = o; s->ps = ns; s->ij++; s->st = 1; s->joins++; }
}
/* ---------------------------------------------------------------- vocoders */
static int32_t srctime(S *s, int32_t c, int mask)                                                            /* output time to source time: 25 ms as they are after each hit, then an even walk to the next hit */
{
    int j = s->np - 1; while (j > 0 && (s->pin[j&255].o > c || !(s->pin[j&255].fl & mask))) j--; Pin *p = &s->pin[j&255]; int k = j + 1; while (k < s->np && !(s->pin[k&255].fl & mask)) k++; int32_t d = c - p->o;
    if (k >= s->np) return d <= V25 ? p->t + d : p->t + V25 + (int32_t)(((int64_t)(d - V25) * s->rate) >> 16);
    int32_t L = s->pin[k&255].t - p->t, Lo = s->pin[k&255].o - p->o, v = MIN(V25, MIN(L / 5 * 3, Lo / 5 * 3)); return d <= v ? p->t + d : p->t + v + (int32_t)((int64_t)(d - v) * (L - v) / (Lo - v));
}
/* where a frame centred at output time c looks: never into the next hit (at nx), and right after the last start nothing but the source as it is */
static uint32_t loud(S *s, int32_t at) { uint32_t e = 0; for (int i = -64; i < 64; i += 2) { int w = i < 0 ? 64 + i : 64 - i, a = s->lr[0][(at + i) & LM] >> 15, b = s->lr[1][(at + i) & LM] >> 15; e += (a * a + b * b) / 64 * w >> 4; } return e; }
static uint32_t loudn(S *s, int32_t at) { uint32_t e = 0; for (int i = -32; i < 32; i++) { int a = s->lr[0][(at + i) & LM] >> 15, b = s->lr[1][(at + i) & LM] >> 15; e += (a * a + b * b) >> 5; } return e; }
static int32_t root(uint32_t x) { uint32_t r = 0, b = 1u << 30; while (b > x) b >>= 2; while (b) { if (x >= r + b) { x -= r + b; r = (r >> 1) + b; } else r >>= 1; b >>= 2; } return r; }  /* Q16 -> Q8 */
static int32_t place(S *s, V *v, int h, int32_t c, int mask, int32_t nx, int half, int keep)
{ int32_t d = c - v->po[h], t; if (d < keep) t = v->pt[h] + d; else t = srctime(s, c, mask); return MAX(0, MIN(t, MAX(nx - half, v->pt[h] + MIN(half, keep)))); }
static void fill22(S *s, int32_t from, int32_t to)                                                                        /* the source without bass at quarter rate, made only where a vocoder needs it; place k = source time 4k */
{
    if (s->hrw < from) s->hrw = from & ~63; int32_t L[256 + 64], R[256 + 64]; static int16_t a[2][256 + 64];
    while (s->hrw < to) { high(s, 4 * s->hrw - 32, 256 + 64, L, R); for (int i = 0; i < 320; i++) { a[0][i] = L[i] >> 4; a[1][i] = R[i] >> 4; } for (int i = 0; i < 64; i++) { s->hr[0][(s->hrw + i) & HM] = dot(a[0] + 4 * i, L4, 64) >> 3; s->hr[1][(s->hrw + i) & HM] = dot(a[1] + 4 * i, L4, 64) >> 3; } s->hrw += 64; }
}
static void look(V *v, int32_t at, int32_t *A)                                                              /* spectrum of both channels around a place */
{ int n = 1 << v->lg; const int32_t *l = v->src, *r = l + v->sm + 1, *w = v->lg == 9 ? WIN9 : WIN8; const uint16_t *rv = v->lg == 9 ? REV9 : REV8; at -= n / 2; for (int i = 0; i < n; i++) { int j = (at + i) & v->sm; int32_t *a = A + 2 * rv[i], g = w[i]; a[0] = MH(l[j], g); a[1] = MH(r[j], g); } fwd(A, v->lg); }
/* turn the phases of bins k0..k1 and lay the result out for the inverse. A: now, C: the frame before; the source moved by hs, the output by H */
static void phase(S *s, V *v, int k0, int k1, const int32_t *A, const int32_t *C, int hs, const int32_t *eq, const int32_t *D, int vd)
{
    int n = 1 << v->lg, h = n / 2, H = v->H; int32_t *P = s->P, *B = v->B, *Rr = v->Rr, *Ri = v->Ri; const uint16_t *rv = v->lg == 9 ? REV9 : REV8; int np = 0; uint16_t *pk = s->pk; int e1 = MIN(k1 + 2, h), e0 = MAX(k0 - 2, 1);
    if (hs != H) { const int32_t *a = A + 2 * e0, *b = A + 2 * (n - e0); for (int k = e0; k < e1; k++, a += 2, b -= 2) P[k] = (mag(a[0], a[1]) >> 1) + (mag(b[0], b[1]) >> 1); for (int k = MAX(k0, e0 + 2); k < MIN(k1, e1 - 2); k++) { int32_t q = P[k]; if (q > P[k-1] && q >= P[k+1] && q > P[k-2] && q >= P[k+2]) pk[np++] = k; } }
    uint32_t inv = hs > 0 ? (65536u + hs / 2) / hs : 0; int kk = k0, j = 0;
    do { int k = np ? pk[j] : k0, m = n - k, ke = j + 1 < np ? (k + pk[j+1]) / 2 + 1 : k1; int32_t qr = 1 << 29, qi = 0;
        if (np) { int32_t a[4], c[4], *a2 = a + 2, *c2 = c + 2; four(A + 2*k, A + 2*m, a); four(C + 2*k, C + 2*m, c);
            int32_t yr = MH(a[0], c[0]) + MH(a[1], c[1]) + MH(a2[0], c2[0]) + MH(a2[1], c2[1]), yi = MH(a[1], c[0]) - MH(a[0], c[1]) - MH(a2[1], c2[0]) + MH(a2[0], c2[1]);
            uint32_t d = ang(yr, yi), w0 = (uint32_t)k << (32 - v->lg); int32_t dev = (int32_t)(d - w0 * hs); uint32_t adv = w0 * H + (hs > 0 ? (uint32_t)(int32_t)(((int64_t)dev * inv) >> 16) * H : 0); int32_t c1, d1; turn(adv - d, &c1, &d1);
            qr = (MH(c1, Rr[k]) - MH(d1, Ri[k])) << 1; qi = (MH(c1, Ri[k]) + MH(d1, Rr[k])) << 1; norm(&qr, &qi);
            if (vd != NOV && k >= 24) { const V *u = &s->v; int i = (k + 1) >> 1; int32_t w = w0 + (int32_t)(((int64_t)dev * inv) >> 16); turn((uint32_t)(((int64_t)w * vd) >> 2), &c1, &d1);      /* during voices: meet the voice vocoder in step */
                int32_t tr = (MH(c1, u->Rr[i]) - MH(d1, u->Ri[i])) << 1, ti = (MH(c1, u->Ri[i]) + MH(d1, u->Rr[i])) << 1, psi = (int32_t)(ang(tr, ti) - ang(qr, qi)); psi = MAX(-STEER, MIN(STEER, psi)); turn(psi, &c1, &d1); int32_t t = (MH(c1, qr) - MH(d1, qi)) << 1; qi = (MH(c1, qi) + MH(d1, qr)) << 1; qr = t; }
            if (D) { four(D + 2*k, D + 2*m, c); yr = MH(a[0], c[0]) + MH(a[1], c[1]) + MH(a2[0], c2[0]) + MH(a2[1], c2[1]); yi = MH(a[0], c[1]) - MH(a[1], c[0]) - MH(a2[0], c2[1]) + MH(a2[1], c2[0]);      /* lean towards the part above the bass, so both meet in step */
                int32_t psi = (int32_t)(ang(yr, yi) - ang(qr, qi)), lim = k >= 17 ? STEER : STEERL; if (yr | yi) { psi = MAX(-lim, MIN(lim, psi)); turn(psi, &c1, &d1); int32_t t = (MH(c1, qr) - MH(d1, qi)) << 1; qi = (MH(c1, qi) + MH(d1, qr)) << 1; qr = t; } } }
        const int32_t *A1 = A + 2 * kk, *A2 = A + 2 * (n - kk); for (int i = kk; i < ke; i++, A1 += 2, A2 -= 2) { if (np) { Rr[i] = qr; Ri[i] = qi; } else { qr = Rr[i]; qi = Ri[i]; } int32_t g = eq[i], gr = MH(qr, g) << 2, gi = MH(qi, g) << 2;
            int32_t a_ = A1[0], c_ = A1[1], *o = B + 2 * rv[i]; o[0] = (MH(a_, gr) - MH(c_, gi)) << 2; o[1] = (MH(a_, gi) + MH(c_, gr)) << 2; a_ = A2[0]; c_ = A2[1]; o = B + 2 * rv[n - i]; o[0] = (MH(a_, gr) + MH(c_, gi)) << 2; o[1] = (MH(c_, gr) - MH(a_, gi)) << 2; }
        kk = ke; j++; } while (j < np);
}
static void back(V *v)                                                                                      /* inverse, window, add */
{ int n = 1 << v->lg, h = n / 2, m = 2 * n - 1; int32_t *B = v->B; const uint16_t *rv = v->lg == 9 ? REV9 : REV8; const int32_t *w = v->lg == 9 ? WIN9 : WIN8; B[0] = B[1] = 0; B[2 * rv[h]] = B[2 * rv[h] + 1] = 0; bwd(B, v->lg); int32_t *l = v->ol, *r = l + 2 * n; int at = v->c - h; for (int i = 0; i < n; i++) { int j = (at + i) & m; int32_t g = v->gn ? MH(w[i], v->gn) << 2 : w[i]; l[j] += MH(B[2*i], g); r[j] += MH(B[2*i+1], g); } }
/* start afresh at output place oa from source place ta: what is still to be played becomes the source itself. top: only above 3.2 kHz */
static void restart(S *s, V *v, const Pin *p, int g, int u, int top)
{
    int32_t oa = (p->o - g + u / 2) / u, ta = (p->t - g + u / 2) / u; v->pt[1] = p->t - g; v->po[1] = p->o - g; if (!top) v->pt[0] = v->pt[1], v->po[0] = v->po[1];
    int n = 1 << v->lg, m = 2 * n - 1; int32_t end = v->c - v->H + n / 2; if (oa < v->c - n / 2 - v->H) { ta += v->c - n / 2 - v->H - oa; oa = v->c - n / 2 - v->H; } if (v == &s->v) { fill22(s, MIN(ta - 32, ta + v->c - v->H - oa - n / 2), ta + (end - oa) + 32); }
    const int32_t *sl = v->src; int32_t F = v->F, len = end - oa; static int32_t cov[1100]; static int16_t t1[1100 + 24], t2[1100 + 24]; const int32_t *w = v->lg == 9 ? WIN9 : WIN8;
    for (int i = 0; i < len; i++) cov[i] = 0; for (int32_t c = v->c - v->H; c > oa - n / 2; c -= v->H) { int a = MAX(0, oa - c + n / 2), b = MIN(n, end - c + n / 2); int32_t *q = cov + a + c - n / 2 - oa; for (; a < b; a++) *q++ += MH(w[a], w[a]) >> 1; }   /* how much of the frames made so far covers each place */
    for (int c = 0; c < 2; c++, sl += v->sm + 1) { int32_t *o = v->ol + c * 2 * n;
        if (top) for (int i = 0; i < len + 24; i++) { t1[i] = o[(oa + i - 10) & m] >> 11; t2[i] = sl[(ta + i - 10) & v->sm] >> 11; }
        for (int i = 0; i < len; i++) { int32_t *z = &o[(oa + i) & m], q, old = *z, keep = 0; if (top) { q = dot(t2 + i, H32, 24) >> 4; int32_t e = dot(t1 + i, H32, 24) >> 4; keep = old - e; old = e; } else q = sl[(ta + i) & v->sm];
            q = MH(q, cov[i]); if (i < F) { int g = FADE[16 * 65 + (i * 64 + 32) / F]; q = (int32_t)(((int64_t)q * g + (int64_t)old * (32768 - g)) >> 15); } *z = keep + q; } }
    int b = top ? 1 : 0; for (int h = b; h < 2; h++) v->sp[h] = ta + (v->c - v->H - oa); v->fresh |= top ? 2 : 3; int k0 = top ? 149 : 0; for (int k = k0; k <= n / 2; k++) { v->Rr[k] = 1 << 29; v->Ri[k] = 0; }
}
/* the voice vocoder's frame, in four parts so that the work is even: prepare, second spectrum, phases, back */
static void voice(S *s, int part)
{
    V *v = &s->v; int N = 512;
    if (part == 0) { v->c = (s->o + DLY) / 4 + 128 + N / 2 + 20; v->c &= ~127;                                   /* the frame that must be ready when the next four blocks are done */
        int32_t lim = v->c - N / 2 + 32; for (int i = MAX(0, s->np - 200); i < s->np; i++) { Pin *p = &s->pin[i&255]; if ((p->o - G25) / 4 >= lim || p->fl & DONE) continue; int e = p->fl & (ED), r = p->fl & (SM | ST); int inv_ = p->voice || (e && v->live); p->fl |= DONE; if (!inv_) continue;
            if (e || r) { if (!v->live) for (int k = 0; k < 2048; k++) ((int32_t *)s->ov)[k] = 0; v->live = 1; restart(s, v, p, G25, 4, 0); s->nR++; if (!p->voice) { v->live = 0; } } else if (p->fl & CO && v->live) { restart(s, v, p, G25, 4, 1); s->nC++; } }
        if (!v->live) return; int32_t nx = 0x3fffffff, ny = nx, a, z; for (int i = s->np - 1; i >= 0 && !(s->pin[i&255].fl & DONE); i--) { Pin *p = &s->pin[i&255]; if (p->fl & (SM | ST | ED)) nx = p->t - G25; if (p->fl & (SM | ST | ED | CO)) ny = p->t - G25; }
        a = place(s, v, 0, 4 * v->c, SM | ST | ED, nx, 2 * N, V25 + G25); z = place(s, v, 1, 4 * v->c, SM | ST | ED, ny, 2 * N, 529 + G25); v->s[0] = a >> 2; v->s[1] = z >> 2; fill22(s, MIN(v->s[0], v->s[1]) - N / 2, MAX(v->s[0], v->s[1]) + N / 2 + 1);
        look(v, v->s[0], v->A[0]); if (v->fresh & 1) look(v, v->sp[0], v->A[2]); return; }
    if (!v->live && part) return;
    if (part == 1) { if (v->s[1] != v->s[0]) look(v, v->s[1], v->A[1]); if (v->fresh & 2 && v->sp[1] != v->sp[0]) look(v, v->sp[1], v->A[3]); }
    if (part == 2) { int32_t *A1 = v->s[1] != v->s[0] ? v->A[1] : v->A[0], *C1 = v->sp[1] != v->sp[0] ? v->A[3] : v->A[2]; int k = 149; phase(s, v, 1, k, v->A[0], v->A[2], v->s[0] - v->sp[0], GH, 0, NOV); phase(s, v, k, TOPB, A1, C1, v->s[1] - v->sp[1], GH, 0, NOV); for (int i = TOPB; i <= 512 - TOPB; i++) { int32_t *o = v->B + 2 * REV9[i]; o[0] = o[1] = 0; } }
    if (part == 3) { back(v); for (int i = 0; i < 2; i++) { int32_t *t = v->A[i]; v->A[i] = v->A[i + 2]; v->A[i + 2] = t; } v->sp[0] = v->s[0]; v->sp[1] = v->s[1]; v->fresh = 0; v->c += v->H; }
}
static int32_t where(S *s, int32_t c) { Item *q = &s->cur; for (int i = s->qr; i < s->qw && s->q[i & 15].o <= c; i++) q = &s->q[i & 15]; return s->po + 2048 < c && s->st > 1 ? -1 : q->s + c - q->o; }   /* source place the joins play at output time c */
static void bass(S *s)
{
    V *v = &s->b; int N = 256; v->c = ((s->o + DLY) / 16 + N / 2 + 12 + 63) & ~63; static int done; if (s->o == HOP) done = 0; int32_t lim = v->c - N / 2 + 12; if (done < s->np - 200) done = s->np - 200;
    for (; done < s->np; done++) { Pin *p = &s->pin[done&255]; if ((p->o - G10) / 16 >= lim) break; if (done && (p->fl & ED || (p->fl & FL && !p->voice))) restart(s, v, p, G10, 16, 0); }
    int32_t c = 16 * v->c, nx = 0x3fffffff; int vo = invoice(s, c); for (int i = done; i < s->np; i++) { Pin *p = &s->pin[i&255]; if (i && (p->fl & ED || (p->fl & FL && !p->voice))) { nx = p->t - G10; break; } }
    int32_t t = place(s, v, 0, c, vo ? SM | ST | ED : 0xffff, nx, 2048, V25 + G10); int32_t a = (t + 8) >> 4, w = srctime(s, c, vo ? SM | ST | ED : 0xffff); if (a < 0) a = 0; v->gn = 0;
    if (!vo && t < w - 16) { uint32_t l1 = loudn(s, MIN(w, nx - 353) >> 4), l0 = loud(s, a); if (l1 < l0) v->gn = root((uint32_t)(((uint64_t)l1 << 16) / (l0 + 1))) << 22; }                          /* a frame that must wait before a hit follows the level the bass really has there */
    
    look(v, a, v->A[0]); if (v->fresh) look(v, v->sp[0], v->A[2]); int32_t *D = 0; if (!vo && a - v->sp[0] != v->H) { int32_t w = where(s, c); if (w >= 0) { D = v->A[1]; look(v, (w + 8) >> 4, D); } } int vd = NOV; if (vo && s->v.live && !s->v.fresh && a - v->sp[0] != v->H) vd = (4 * v->c - (s->v.c - s->v.H)) - (4 * a - s->v.sp[0]);
    phase(s, v, 1, 128, v->A[0], v->A[2], a - v->sp[0], GL, D, vd); back(v); int32_t *q = v->A[0]; v->A[0] = v->A[2]; v->A[2] = q; v->sp[0] = v->sp[1] = a; v->fresh = 0; v->c += v->H;
}
/* ---------------------------------------------------------------- output */
void planned_pull(S *s, int16_t *out)
{
    int32_t L[HOP], R[HOP], L2[HOP], R2[HOP]; int o = s->o; if (!(o & 1023)) sections(s, s->p - AHEAD + 22050);
    for (int i = 0, z = s->qw - s->qr < 3 ? 3 : 1; i < z || (i < 12 && s->po - o < 4000); i++) { int st = s->st; plan(s, 2); if (st == 3 && s->po - o > 1500) break; if (st == 2) { if (s->c < s->c1 && s->st == 2 && s->po + s->c0 - s->ps > o + 6000) break; } }
    if ((o & 1023) == HOP) bass(s); voice(s, (o >> 7) & 3);
    /* the source above the bass, with its joins */
    for (int i = 0; i < HOP;) { Item *q = s->qr < s->qw ? &s->q[s->qr & 15] : 0; int n = HOP - i; int32_t t = o + i; if (q && q->o <= t && !(s->fade == 2 && 0)) { if (q->o < t) s->late++; s->old = s->cur; s->cur = *q; s->cur.s += t - q->o; s->cur.o = t; s->qr++; q = s->qr < s->qw ? &s->q[s->qr & 15] : 0; } if (q && q->o - t < n) n = MAX(1, q->o - t);
        int32_t d = t - s->cur.o; high(s, s->cur.s + d, n, L + i, R + i); if (d < s->cur.w) { int m = MIN(n, s->cur.w - d); high(s, s->old.s + (t - s->old.o), m, L2, R2); const int16_t *f = FADE + 65 * s->cur.r; int w = s->cur.w, k = w == 66 ? 63550 : 15888; for (int j = 0; j < m; j++) { int p = ((d + j) * k + k / 2) >> 16, g = f[p], h = f[64 - p]; L[i+j] = (MH(L[i+j], g << 16) + MH(L2[j], h << 16)) << 1; R[i+j] = (MH(R[i+j], g << 16) + MH(R2[j], h << 16)) << 1; } }
        i += n; }
    /* bass back to full rate; both wait DLY samples in the line */
    int32_t *Y[2] = { L, R }; int z = o + DLY; for (int c = 0; c < 2; c++) { int32_t *b = s->ob[c], *y = Y[c], *d = s->dl[c]; for (int i = 0; i < HOP; i += 16) { int k = (z + i) >> 4; int32_t b0 = b[(k-1)&511], b1 = b[k&511], b2 = b[(k+1)&511], b3 = b[(k+2)&511]; const int32_t *p = UP16; for (int j = 0; j < 16; j++, p += 4) { int32_t v = MH(b0, p[0]) + MH(b1, p[1]) + MH(b2, p[2]) + MH(b3, p[3]); d[(z + i + j) & 255] = v; } b[(k - 2) & 511] = 0; } (void)y; }
    /* voices: what the vocoder says minus what the joins say, below 4.3 kHz only */
    int want = invoice(s, o - 160), any = want || s->wmix; int32_t *dn; 
    { static int16_t f[2][HOP + 64], u[2][HOP / 4 + 16]; static int32_t yy[2][HOP + 64]; int32_t wm0 = s->wmix; if (!o) for (int c = 0; c < 2; c++) { for (int i = 0; i < 64; i++) f[c][HOP + i] = 0; for (int i = 0; i < 16; i++) u[c][HOP / 4 + i] = 0; for (int i = 0; i < 64; i++) yy[c][HOP + i] = 0; }
      for (int c = 0; c < 2; c++) { int32_t *y = Y[c], *d = s->dl[c], *q = yy[c]; int16_t *g = f[c], *h = u[c]; for (int i = 0; i < 64; i++) q[i] = q[HOP + i]; for (int i = 0; i < HOP; i++) q[64 + i] = y[i]; for (int i = 0; i < 64; i++) g[i] = g[HOP + i]; for (int i = 0; i < HOP; i++) g[64 + i] = y[i] >> 4; for (int i = 0; i < 16; i++) h[i] = h[HOP / 4 + i];
        /* place 64+i of g is time o+i; h[16+i] is time o+4i-28 */
        if (any) { int32_t *ov = s->ov[c]; for (int i = 0; i < HOP / 4; i++) { int32_t t = (o >> 2) + i - 7, v = ov[t & 1023]; v = (v >> 10) + (v >> 12) + (v >> 14) + (v >> 16); ov[(t - 28) & 1023] = 0; v -= dot(g + 4 * i + 4, L4, 64) >> 15; h[16 + i] = MAX(-32768, MIN(32767, v)); } }
        else for (int i = 0; i < HOP / 4; i++) h[16 + i] = 0;
        int32_t wm = wm0, tgt = want ? 32768 : 0; q += 64 - YD;
        for (int i = 0; i < HOP; i++) { int32_t bs = d[(o + i - YD) & 255]; bs += (bs >> 2) + (bs >> 4) + (bs >> 6) + (bs >> 8); y[i] = q[i] + (bs >> BSH); }
        if (any) for (int i = 0; i < HOP; i += 4) { if (wm != tgt) wm = wm < tgt ? MIN(tgt, wm + 248) : MAX(tgt, wm - 248); int32_t k = wm >> 1; const int16_t *e = h + 1 + (i >> 2), *f = U4; for (int j = 0; j < 4; j++, f += 16) y[i + j] += ((dot(e, f, 16) >> 15) * k) >> 10; }
        s->wmix = wm; } }
    /* limiter: looks LK blocks ahead, so the level bends over about 6 ms and adds no audible edge; lets go slowly */
    int32_t pk = 0; for (int i = 0; i < HOP; i++) { int32_t a = ABS(L[i]), b = ABS(R[i]); a = MAX(a, b); if (a > pk) pk = a; }
    int n = s->ln++; int32_t m = pk > LIM ? (int32_t)(((int64_t)LIM << 15) / pk) : 32768, g0 = s->gain, to = 0; s->lg[n & 7] = 32768 - m;      /* stored as reductions, so a cleared state means none */
    for (int i = 1; i <= LK; i++) m = MIN(m, 32768 - s->lg[(n - i) & 7]);
    int32_t rel = 32768 - s->hold; rel += ((32768 - rel) >> LREL) + 1; m = MIN(m, rel); s->hold = 32768 - m; s->lm[n & 7] = 32768 - m; for (int i = 0; i < LK; i++) to += s->lm[(n - i) & 7]; to = 32768 - (to + LK - 1) / LK; int32_t st = to - g0;
    for (int i = 0; i < HOP; i++) { int32_t k = g0 + ((st * (i + 1)) >> 7); int j = ((n & 7) << 7) + i, e = (j - LK * HOP) & 1023; for (int c = 0; c < 2; c++) { int32_t *y = Y[c], v; s->dn2[c][j] = y[i]; v = s->dn2[c][e]; if (k != 32768) v = MH(v, k << 15) << 2; v = (v + 4) >> 3; if (v > KNEE) { int32_t d = MIN(v - KNEE, 7786); v = KNEE + d - d * d / 15572; } else if (v < -KNEE) { int32_t d = MIN(-v - KNEE, 7786); v = -KNEE - d + d * d / 15572; } out[2*i+c] = v; } } s->gain = to;
    s->o += HOP; s->p = AHEAD + (int32_t)(((int64_t)s->o * s->rate) >> 16);
}
