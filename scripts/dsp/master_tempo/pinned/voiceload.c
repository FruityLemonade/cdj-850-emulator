/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Load test of the voice path (../pinned/blend.py) for the SH7263: stereo phase vocoder with peak locking at half rate (N = 1024, overlap 4)
 * and at 1/16 rate for the bass (N = 256), one fixed gain per bin. Integer arithmetic. No restarts at hits.
 * -DDRUM: drum part instead of the vocoder above 350 Hz (drumload.h); -DDRUM -DMID: both together, the busiest case. */
#include "vt.h"
enum { HOP = 128 };
#define RONE (1 << 29)
#ifndef LD
#define LD 16
#endif
typedef struct { int n, na, p, o; uint32_t pf, rate; int32_t hh[2][16], hl[2][256]; int hi_, li_; int wpos, lw;
    int32_t hr[2][4096], lr[2][1024], oh[2][1024], ol[2][256], A[2][2048], B[2048], Rr[513], Ri[513], lRr[129], lRi[129], lA[2][512], P[513]; uint16_t pk[513]; int32_t gain[513], lg[129], hist[2][8], sw, lsw, sp, lp, peaks, up[2][16], ul[2]; int oph, opl; } S;
#define MH(a,b) ((int32_t)(((int64_t)(a) * (b)) >> 32))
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
    int n = 1 << lg; for (int32_t *b = x, *e = x + 2 * n; b < e; b += 512) {              /* 256 points at a time, so they stay in the cache */
        for (int32_t *q = b; q < b + 512; q += 8) { int32_t a = (q[0] >> 2) + (q[2] >> 2), c = (q[1] >> 2) + (q[3] >> 2), d = (q[0] >> 2) - (q[2] >> 2), f = (q[1] >> 2) - (q[3] >> 2), g = (q[4] >> 2) + (q[6] >> 2), h = (q[5] >> 2) + (q[7] >> 2), k = (q[4] >> 2) - (q[6] >> 2), l = (q[5] >> 2) - (q[7] >> 2); 
            q[0] = a + g; q[1] = c + h; q[4] = a - g; q[5] = c - h; q[2] = d + l; q[3] = f - k; q[6] = d - l; q[7] = f + k; }
        r4f(b, 4, 16, TW, 64); r4f(b, 16, 4, TW, 16); r4f(b, 64, 1, TW, 4); }
    if (lg == 10) r4f(x, 256, 1, TW, 1);
}
static void r4i(int32_t *x, int l, int cnt, const int32_t *t, int ts)
{
    for (int k = 0; k < l; k++) {
        const int32_t *a1 = t + 2 * k * ts, *a2 = t + 4 * k * ts, *a3 = t + 6 * k * ts; int32_t c1 = a1[0], s1 = a1[1], c2 = a2[0], s2 = a2[1], c3 = a3[0], s3 = a3[1]; s1 = -s1; s2 = -s2; s3 = -s3;
        int32_t *q = x + 2 * k; for (int c = 0; c < cnt; c++, q += 8 * l) {
            int32_t *p1 = q + 2 * l, *p2 = p1 + 2 * l, *p3 = p2 + 2 * l, ar = q[0] , ai = q[1] , u, v; u = p1[0]; v = p1[1]; int32_t br = (MH(u, c2) - MH(v, s2)) * 2, bi = (MH(u, s2) + MH(v, c2)) * 2;
            int32_t Ar = ar + br, Ai = ai + bi, Br = ar - br, Bi = ai - bi; u = p2[0]; v = p2[1]; int32_t cr = (MH(u, c1) - MH(v, s1)) * 2, ci = (MH(u, s1) + MH(v, c1)) * 2; u = p3[0]; v = p3[1]; int32_t dr = (MH(u, c3) - MH(v, s3)) * 2, di = (MH(u, s3) + MH(v, c3)) * 2;
            int32_t Cr = cr + dr, Ci = ci + di, Dr = cr - dr, Di = ci - di; Dr = -Dr; Di = -Di;
            q[0] = Ar + Cr; q[1] = Ai + Ci; p2[0] = Ar - Cr; p2[1] = Ai - Ci; p1[0] = Br + Di; p1[1] = Bi - Dr; p3[0] = Br - Di; p3[1] = Bi + Dr; } }
}
static void bwd(int32_t *x, int lg)
{
    int n = 1 << lg; for (int32_t *b = x, *e = x + 2 * n; b < e; b += 512) {              /* 256 points at a time, so they stay in the cache */
        for (int32_t *q = b; q < b + 512; q += 8) { int32_t a = (q[0] ) + (q[2] ), c = (q[1] ) + (q[3] ), d = (q[0] ) - (q[2] ), f = (q[1] ) - (q[3] ), g = (q[4] ) + (q[6] ), h = (q[5] ) + (q[7] ), k = (q[4] ) - (q[6] ), l = (q[5] ) - (q[7] ); k = -k; l = -l;
            q[0] = a + g; q[1] = c + h; q[4] = a - g; q[5] = c - h; q[2] = d + l; q[3] = f - k; q[6] = d - l; q[7] = f + k; }
        r4i(b, 4, 16, TW, 64); r4i(b, 16, 4, TW, 16); r4i(b, 64, 1, TW, 4); }
    if (lg == 10) r4i(x, 256, 1, TW, 1);
}
static inline int nlz(uint32_t x) { int n = 0; if (!(x >> 16)) { n = 16; x <<= 16; } if (!(x >> 24)) { n += 8; x <<= 8; } while (!(x >> 31)) { n++; x <<= 1; } return n; }
static void norm(int32_t *a, int32_t *b)                               /* a + jb to length 2^29 */
{
    uint32_t m = (uint32_t)(*a < 0 ? -*a : *a) | (uint32_t)(*b < 0 ? -*b : *b); if (!m) { *a = 1 << 29; *b = 0; return; }
    int s = nlz(m) - 2; int32_t x = s >= 0 ? *a << s : *a >> -s, y = s >= 0 ? *b << s : *b >> -s; uint32_t e = (uint32_t)MH(x, x) + (uint32_t)MH(y, y); /* 2^26 .. 2^29 */
    int k = e >= 1u << 28 ? 0 : e >= 1u << 26 ? 1 : 2; e <<= 2 * k; int32_t g = ISQ[(e >> 20) & 1023]; /* table of 1/sqrt, 10 bits */
    *a = MH(x << k, g) ; *b = MH(y << k, g);
}
static uint32_t ang(int32_t x, int32_t y)                               /* angle, 2^32 = one turn; table with 1024 steps an octant, straight line between */
{
    uint32_t a = 0; if (y < 0) { x = -x; y = -y; a = 1u << 31; } if (x < 0) { int32_t t = x; x = y; y = -t; a += 1u << 30; }
    int f = y > x; if (f) { int32_t t = x; x = y; y = t; } if (!x) return a; int n = nlz(x); uint32_t q = ((uint32_t)y << (n > 1 ? n - 1 : 0) >> (n > 1 ? 0 : 1)) / (((uint32_t)x << (n > 1 ? n - 1 : 0) >> (n > 1 ? 0 : 1)) >> 16 | 1);
    if (q > 65535) q = 65535; int k = q >> 6; uint32_t v = ATN[k] + (((ATN[k+1] - ATN[k]) * (q & 63)) >> 6); return f ? a + (1u << 30) - v : a + v;
}
static void turn(uint32_t p, int32_t *c, int32_t *d) { int k = p >> 22, f = (p >> 12) & 1023; *c = SC[k + 256] + (((SC[k + 257] - SC[k + 256]) >> 10) * f); *d = SC[k] + (((SC[k + 1] - SC[k]) >> 10) * f); }
/* A: this frame, C: the one before (swapped by the caller). hs: how far the source moved, H: how far the output moves */
static inline int32_t mag(int32_t a, int32_t b) { if (a < 0) a = -a; if (b < 0) b = -b; if (a < b) { int32_t t = a; a = b; b = t; } return a + (b >> 2) + (b >> 3); }   /* size without squaring, so quiet treble does not round to nothing */
static inline void four(const int32_t *a, const int32_t *b, int32_t *o) { int32_t m = (a[0] ^ a[0] >> 31) | (a[1] ^ a[1] >> 31) | (b[0] ^ b[0] >> 31) | (b[1] ^ b[1] >> 31); int n = m ? nlz(m) - 2 : 0; if (n < 0) n = 0; o[0] = a[0] << n; o[1] = a[1] << n; o[2] = b[0] << n; o[3] = b[1] << n; }
static void frame(S *s, const int32_t *rg, int mask, int at, int hs, int H, int lg, const int32_t *w, int32_t *Rr, int32_t *Ri, int32_t *A, const int32_t *C, int32_t *ola, int nola, int oph, const int32_t *eq)
{
    int n = 1 << lg, h = n / 2; int32_t *P = s->P, *B = s->B; const int32_t *l = rg, *r = rg + mask + 1; const uint16_t *rv = lg == 10 ? REV10 : REV8; uint32_t inv = hs > 0 ? 65536u / hs : 0;
    if (s->o < 24000 && lg == 10 || s->o < 24000 && lg == 8) for (int k = 0; k <= h; k++) { Rr[k] = RONE; Ri[k] = 0; }   /* phases start together, as after a hit */
    for (int i = 0; i < n; i++) { int j = (at + i) & mask; int32_t v = w[i]; int32_t *a = A + 2 * rv[i]; a[0] = MH(l[j], v); a[1] = MH(r[j], v); }
    fwd(A, lg);
    { const int32_t *a = A + 2, *b = A + 2 * n - 2; for (int k = 1; k < h; k++, a += 2, b -= 2) P[k] = (mag(a[0], a[1]) >> 1) + (mag(b[0], b[1]) >> 1); }
    P[0] = P[h] = 0; int np = 0; uint16_t *pk = s->pk; for (int k = 2; k < h - 2; k++) { int32_t v = P[k]; if (v > P[k-1] && v >= P[k+1] && v > P[k-2] && v >= P[k+2]) pk[np++] = k; } s->peaks += np;
    int k0 = 1; for (int j = 0; j < np; j++) {
        int k = pk[j], m = n - k, k1 = j + 1 < np ? (k + pk[j+1]) / 2 + 1 : h; int32_t a[4], c[4], *a2 = a + 2, *c2 = c + 2; four(A + 2*k, A + 2*m, a); four(C + 2*k, C + 2*m, c);
        int32_t yr = MH(a[0], c[0]) + MH(a[1], c[1]) + MH(a2[0], c2[0]) + MH(a2[1], c2[1]), yi = MH(a[1], c[0]) - MH(a[0], c[1]) - MH(a2[1], c2[0]) + MH(a2[0], c2[1]);
        uint32_t d = ang(yr, yi), w0 = (uint32_t)k << (32 - lg); int32_t dev = (int32_t)(d - w0 * hs); uint32_t adv = w0 * H + (uint32_t)(((int64_t)dev * inv) >> 16) * H; int32_t c1, d1; turn(adv - d, &c1, &d1);
        int32_t qr = (MH(c1, Rr[k]) - MH(d1, Ri[k])) << 1, qi = (MH(c1, Ri[k]) + MH(d1, Rr[k])) << 1; norm(&qr, &qi); int32_t *x = B, *A1 = A + 2 * k0, *A2 = A + 2 * (n - k0);
        for (int i = k0; i < k1; i++, A1 += 2, A2 -= 2) { int32_t gr = qr, gi = qi; Rr[i] = qr; Ri[i] = qi; if (eq) { int32_t g = eq[i]; gr = MH(qr, g) << 2; gi = MH(qi, g) << 2; }      /* turned spectrum straight into the order the inverse wants */
            int32_t a_ = A1[0], c_ = A1[1]; int32_t *o = x + 2 * rv[i]; o[0] = (MH(a_, gr) - MH(c_, gi)) << 2; o[1] = (MH(a_, gi) + MH(c_, gr)) << 2; a_ = A2[0]; c_ = A2[1]; o = x + 2 * rv[n - i]; o[0] = (MH(a_, gr) + MH(c_, gi)) << 2; o[1] = (MH(c_, gr) - MH(a_, gi)) << 2; } k0 = k1; }
    if (!np) for (int i = 0; i < 2 * n; i++) B[i] = 0; B[0] = B[1] = 0; B[2 * rv[h]] = B[2 * rv[h] + 1] = 0; bwd(B, lg); int32_t *ol = ola, *or_ = ola + nola;
    for (int i = 0; i < n; i++) { int j = (oph + i) & (nola - 1); int32_t v = w[i]; ol[j] += MH(B[2*i], v); or_[j] += MH(B[2*i+1], v); }
}
void planned_init(S *s, int32_t rate) { for (uint32_t i = 0; i < sizeof *s / 4; i++) ((int32_t *)s)[i] = 0; s->rate = 65536 + rate; for (int i = 0; i < 513; i++) s->Rr[i] = 1 << 29; for (int i = 0; i < 129; i++) s->lRr[i] = 1 << 29; for (int i = 0; i < 513; i++) s->gain[i] = GH[i]; for (int i = 0; i < 129; i++) s->lg[i] = GL[i]; }
#ifdef DRUM
#include "drumload.h"
#endif
void planned_push(S *s, const int16_t *in)
{
    for (int i = 0; i < HOP; i += 2) { for (int c = 0; c < 2; c++) { int32_t *h = s->hh[c]; int q = s->hi_; h[q & 15] = in[2*i+c]; h[(q+1) & 15] = in[2*i+2+c];      /* half-band filter, 15 taps, into the half-rate ring */
            int32_t v = 0; v += HB[0] * (h[(q+1)&15] + h[(q-13)&15]); v += HB[1] * (h[(q-1)&15] + h[(q-11)&15]); v += HB[2] * (h[(q-3)&15] + h[(q-9)&15]); v += HB[3] * (h[(q-5)&15] + h[(q-7)&15]); v += h[(q-6)&15] << 14; s->hr[c][s->wpos & 4095] = v >> 3;
            s->ul[c] += v >> 6; if ((s->wpos & 7) == 7) { int32_t *l = s->hl[c]; l[s->lw & 15] = s->ul[c]; int32_t t = 0; for (int k = 0; k < 16; k++) t += MH(l[(s->lw - k) & 15], LP[k]); s->lr[c][s->lw & 1023] = t << 1; s->ul[c] = 0; } }
        s->hi_ += 2; if ((s->wpos & 7) == 7) s->lw++; s->wpos++; }
#ifdef DRUM
    drum(&DR, in);
#endif
    s->n++;
}
void planned_pull(S *s, int16_t *out)
{
#if !defined(DRUM) || defined(MID)
    if (!(s->o & 511)) { frame(s, s->hr[0], 4095, s->p / 2, s->p / 2 - s->sp, 256, 10, WIN10, s->Rr, s->Ri, s->A[s->sw & 1], s->A[~s->sw & 1], s->oh[0], 1024, s->oph, s->gain); s->sw++; s->sp = s->p / 2; }
#endif
    if ((s->o & 1023) == 256) { frame(s, s->lr[0], 1023, s->p / 16, s->p / 16 - s->lp, 64, 8, WIN8, s->lRr, s->lRi, s->lA[s->lsw & 1], s->lA[~s->lsw & 1], s->ol[0], 256, s->opl, s->lg); s->lsw++; s->lp = s->p / 16; }
    for (int i = 0; i < HOP; i += 2) for (int c = 0; c < 2; c++) {     /* back to full rate, bass by straight lines */
        int j = (s->oph + ((s->o & 511) + i) / 2) & 1023, m = (s->o + i) & 1023; int32_t *u = s->up[c]; int q = (s->o + i) / 2; u[q & 15] = s->oh[c][j]; s->oh[c][j] = 0;
        int32_t v = MH(u[q&15] + u[(q-7)&15], HB[0] << 16) + MH(u[(q-1)&15] + u[(q-6)&15], HB[1] << 16) + MH(u[(q-2)&15] + u[(q-5)&15], HB[2] << 16) + MH(u[(q-3)&15] + u[(q-4)&15], HB[3] << 16);
        int a = (s->opl + ((m + LD) >> 4)) & 255, f = (m + LD) & 15; int32_t *y = s->hist[c]; if (!f) { y[3] = y[2]; y[2] = y[1]; y[1] = y[0]; y[0] = s->ol[c][a]; }
        const int32_t *p = PF + 4 * f; int32_t t = (u[(q-3)&15] >> 4) + (MH(y[0], p[0]) + MH(y[1], p[1]) + MH(y[2], p[2]) + MH(y[3], p[3])), t2 = (v >> 2) + (MH(y[0], p[4]) + MH(y[1], p[5]) + MH(y[2], p[6]) + MH(y[3], p[7]));
        t += t >> 2; t += t >> 4; t2 += t2 >> 2; t2 += t2 >> 4; t = (t + 32) >> 6; t2 = (t2 + 32) >> 6;
#ifdef DRUM
        { int at = (DR.w - 7000 - DR.src + i) & 16382; const int16_t *rg = c ? DR.r : DR.l; int fd = i < 64 ? i << 9 : 32767; t += (rg[at] * fd + rg[(at + 512) & 16383] * (32767 - fd)) >> 15; t2 += (rg[at+1] * fd + rg[(at + 513) & 16383] * (32767 - fd)) >> 15; }
#endif
        out[2*i+c] = t > 32767 ? 32767 : t < -32768 ? -32768 : t; out[2*i+2+c] = t2 > 32767 ? 32767 : t2 < -32768 ? -32768 : t2; }
    s->o += HOP; if (!(s->o & 511)) s->oph += 256; if (!(s->o & 1023)) { for (int i = 0; i < 64; i++) s->ol[0][(s->opl + i) & 255] = s->ol[1][(s->opl + i) & 255] = 0; s->opl += 64; }
    s->pf += (s->rate & 65535) * HOP; s->p += (s->rate >> 16) * HOP + (s->pf >> 16); s->pf &= 65535;
}
