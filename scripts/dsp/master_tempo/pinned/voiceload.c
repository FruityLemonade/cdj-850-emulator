/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Load test of the voice path (../pinned/blend.py) for the SH7263: stereo phase vocoder with peak locking at half rate (N = 1024, overlap 4)
 * and at 1/16 rate for the bass (N = 256), 27-band level correction. Integer arithmetic. No hits, no hats: those are counted separately. */
#include "vt.h"
enum { HOP = 128 };
typedef struct { int n, na, p, o; uint32_t pf, rate; int32_t hh[2][16], hl[2][256]; int hi_, li_; int wpos, lw;
    int32_t hr[2][4096], lr[2][1024], oh[2][1024], ol[2][256], A[2048], B[2048], pA[2048], Rr[513], Ri[513], lRr[129], lRi[129], plA[512], P[513]; uint16_t pk[513]; int32_t gain[28], up[2][16], ul[2]; int oph, opl; } S;
#define MH(a,b) ((int32_t)(((int64_t)(a) * (b)) >> 32))
/* input already in bit-reversed order; output is 1/n (forward and inverse alike) */
static void r4(int32_t *x, int l, int cnt, const int32_t *t, int ts, int inv)
{
    for (int k = 0; k < l; k++) {
        const int32_t *a1 = t + 2 * k * ts, *a2 = t + 4 * k * ts, *a3 = t + 6 * k * ts; int32_t c1 = a1[0], s1 = a1[1], c2 = a2[0], s2 = a2[1], c3 = a3[0], s3 = a3[1]; if (inv) { s1 = -s1; s2 = -s2; s3 = -s3; }
        int32_t *q = x + 2 * k; for (int c = 0; c < cnt; c++, q += 8 * l) {
            int32_t *p1 = q + 2 * l, *p2 = p1 + 2 * l, *p3 = p2 + 2 * l, ar = q[0] >> 2, ai = q[1] >> 2, u, v; u = p1[0]; v = p1[1]; int32_t br = (MH(u, c2) - MH(v, s2)) >> 1, bi = (MH(u, s2) + MH(v, c2)) >> 1;
            int32_t Ar = ar + br, Ai = ai + bi, Br = ar - br, Bi = ai - bi; u = p2[0]; v = p2[1]; int32_t cr = (MH(u, c1) - MH(v, s1)) >> 1, ci = (MH(u, s1) + MH(v, c1)) >> 1; u = p3[0]; v = p3[1]; int32_t dr = (MH(u, c3) - MH(v, s3)) >> 1, di = (MH(u, s3) + MH(v, c3)) >> 1;
            int32_t Cr = cr + dr, Ci = ci + di, Dr = cr - dr, Di = ci - di; if (inv) { Dr = -Dr; Di = -Di; }
            q[0] = Ar + Cr; q[1] = Ai + Ci; p2[0] = Ar - Cr; p2[1] = Ai - Ci; p1[0] = Br + Di; p1[1] = Bi - Dr; p3[0] = Br - Di; p3[1] = Bi + Dr; } }
}
static void fft(int32_t *x, int lg, int inv)
{
    int n = 1 << lg; for (int32_t *b = x, *e = x + 2 * n; b < e; b += 512) {              /* 256 points at a time, so they stay in the cache */
        for (int32_t *q = b; q < b + 512; q += 8) { int32_t a = (q[0] >> 2) + (q[2] >> 2), c = (q[1] >> 2) + (q[3] >> 2), d = (q[0] >> 2) - (q[2] >> 2), f = (q[1] >> 2) - (q[3] >> 2), g = (q[4] >> 2) + (q[6] >> 2), h = (q[5] >> 2) + (q[7] >> 2), k = (q[4] >> 2) - (q[6] >> 2), l = (q[5] >> 2) - (q[7] >> 2); if (inv) { k = -k; l = -l; }
            q[0] = a + g; q[1] = c + h; q[4] = a - g; q[5] = c - h; q[2] = d + l; q[3] = f - k; q[6] = d - l; q[7] = f + k; }
        r4(b, 4, 16, TW, 64, inv); r4(b, 16, 4, TW, 16, inv); r4(b, 64, 1, TW, 4, inv); }
    if (lg == 10) r4(x, 256, 1, TW, 1, inv);
}
static inline int nlz(uint32_t x) { int n = 0; if (!(x >> 16)) { n = 16; x <<= 16; } if (!(x >> 24)) { n += 8; x <<= 8; } while (!(x >> 31)) { n++; x <<= 1; } return n; }
static void norm(int32_t *a, int32_t *b)                               /* a + jb to length 2^29 */
{
    uint32_t m = (uint32_t)(*a < 0 ? -*a : *a) | (uint32_t)(*b < 0 ? -*b : *b); if (!m) { *a = 1 << 29; *b = 0; return; }
    int s = nlz(m) - 2; int32_t x = s >= 0 ? *a << s : *a >> -s, y = s >= 0 ? *b << s : *b >> -s; uint32_t e = (uint32_t)MH(x, x) + (uint32_t)MH(y, y); /* 2^26 .. 2^29 */
    int k = e >= 1u << 28 ? 0 : e >= 1u << 26 ? 1 : 2; e <<= 2 * k; int32_t g = ISQ[(e >> 20) & 1023]; /* table of 1/sqrt, 10 bits */
    *a = MH(x << k, g) ; *b = MH(y << k, g);
}
static void frame(S *s, const int32_t *rg, int mask, int at, int H, int lg, const int32_t *w, int32_t *Rr, int32_t *Ri, int32_t *pA, int32_t *ola, int nola, int oph, int lev)
{
    int n = 1 << lg, h = n / 2; int32_t *A = s->A, *B = s->B, *P = s->P; const int32_t *l = rg, *r = rg + mask + 1; const uint16_t *rv = lg == 10 ? REV10 : REV8;
    for (int i = 0; i < n; i++) { int j = (at + i) & mask, k = (at - H + i) & mask; int32_t v = w[i]; int32_t *a = A + 2 * rv[i], *b = B + 2 * rv[i]; a[0] = MH(l[j], v); a[1] = MH(r[j], v); b[0] = MH(l[k], v); b[1] = MH(r[k], v); }
    fft(A, lg, 0); fft(B, lg, 0);
    /* both channels sit in one transform: bins k and n-k together carry left and right, and so does their summed cross product */
    for (int k = 1; k < h; k++) { int m = n - k; P[k] = MH(A[2*k], A[2*k]) + MH(A[2*k+1], A[2*k+1]) + MH(A[2*m], A[2*m]) + MH(A[2*m+1], A[2*m+1]); }
    P[0] = P[h] = 0; int np = 0; uint16_t *pk = s->pk;
    for (int k = 2; k < h - 2; k++) { int32_t v = P[k]; if (v > P[k-1] && v >= P[k+1] && v > P[k-2] && v >= P[k+2]) pk[np++] = k; }
    int k0 = 1; for (int j = 0; j < np; j++) {                          /* phase only at the peaks; every other bin follows its peak */
        int k = pk[j], m = n - k, k1 = j + 1 < np ? (k + pk[j+1]) / 2 + 1 : h; const int32_t *a = A + 2*k, *b = B + 2*k, *c = pA + 2*k, *a2 = A + 2*m, *b2 = B + 2*m, *c2 = pA + 2*m;
        int32_t xr = MH(a[0], b[0]) + MH(a[1], b[1]) + MH(a2[0], b2[0]) + MH(a2[1], b2[1]), xi = MH(a[1], b[0]) - MH(a[0], b[1]) - MH(a2[1], b2[0]) + MH(a2[0], b2[1]);
        int32_t yr = MH(a[0], c[0]) + MH(a[1], c[1]) + MH(a2[0], c2[0]) + MH(a2[1], c2[1]), yi = MH(a[1], c[0]) - MH(a[0], c[1]) - MH(a2[1], c2[0]) + MH(a2[0], c2[1]);
        norm(&xr, &xi); norm(&yr, &yi); int32_t tr = (MH(xr, yr) + MH(xi, yi)) << 3, ti = (MH(xi, yr) - MH(xr, yi)) << 3, qr = (MH(tr, Rr[k]) - MH(ti, Ri[k])) << 3, qi = (MH(tr, Ri[k]) + MH(ti, Rr[k])) << 3; norm(&qr, &qi);
        for (int i = k0; i < k1; i++) { Rr[i] = qr; Ri[i] = qi; } k0 = k1; }
    for (int i = 0; i < 2 * n; i++) pA[i] = A[i];
    int b = 0; int32_t g = s->gain[0]; for (int k = 1; k < h; k++) { int m = n - k; if (lev && k == EDGE[b + 1]) g = s->gain[++b]; int32_t qr = lev ? MH(Rr[k], g) << 2 : Rr[k], qi = lev ? MH(Ri[k], g) << 2 : Ri[k];
        int32_t a = A[2*k], c = A[2*k+1]; A[2*k] = (MH(a, qr) - MH(c, qi)) << 2; A[2*k+1] = (MH(a, qi) + MH(c, qr)) << 2; a = A[2*m]; c = A[2*m+1]; A[2*m] = (MH(a, qr) + MH(c, qi)) << 2; A[2*m+1] = (MH(c, qr) - MH(a, qi)) << 2; }
    for (int i = 0; i < n; i++) { int j = rv[i]; if (j > i) { int32_t a = A[2*i], b = A[2*i+1]; A[2*i] = A[2*j]; A[2*i+1] = A[2*j+1]; A[2*j] = a; A[2*j+1] = b; } }
    fft(A, lg, 1); int32_t *ol = ola, *or_ = ola + nola;
    for (int i = 0; i < n; i++) { int j = (oph + i) & (nola - 1); int32_t v = w[i]; ol[j] += MH(A[2*i], v); or_[j] += MH(A[2*i+1], v); }
    if (lev) { for (int i = 0; i < n; i++) { int j = (oph + i) & (nola - 1); int32_t *b = B + 2 * rv[i]; b[0] = MH(ol[j], w[i]); b[1] = MH(or_[j], w[i]); }    /* what came out, band by band, against what went in */
        fft(B, lg, 0); int32_t e = 0, f = 0; b = 0; for (int k = 1; k < h; k++) { int m = n - k; if (k == EDGE[b + 1]) { int32_t q = (int32_t)(((int64_t)(e + 1) << 20) / (f + 1)); s->gain[b] += (((1 << 30) - 0) - s->gain[b]) >> 3; s->gain[b] += q >> 24; b++; e = f = 0; } e += P[k] >> 6; f += (MH(B[2*k], B[2*k]) + MH(B[2*k+1], B[2*k+1]) + MH(B[2*m], B[2*m]) + MH(B[2*m+1], B[2*m+1])) >> 6; } }
}
void planned_init(S *s, int32_t rate) { for (uint32_t i = 0; i < sizeof *s / 4; i++) ((int32_t *)s)[i] = 0; s->rate = 65536 + rate; for (int i = 0; i < 513; i++) s->Rr[i] = 1 << 29; for (int i = 0; i < 129; i++) s->lRr[i] = 1 << 29; for (int i = 0; i < 28; i++) s->gain[i] = 1 << 30; }
void planned_push(S *s, const int16_t *in)
{
    for (int i = 0; i < HOP; i += 2) { for (int c = 0; c < 2; c++) { int32_t *h = s->hh[c]; int q = s->hi_; h[q & 15] = in[2*i+c]; h[(q+1) & 15] = in[2*i+2+c];      /* half-band filter, 15 taps, into the half-rate ring */
            int32_t v = 0; v += HB[0] * (h[(q+1)&15] + h[(q-13)&15]); v += HB[1] * (h[(q-1)&15] + h[(q-11)&15]); v += HB[2] * (h[(q-3)&15] + h[(q-9)&15]); v += HB[3] * (h[(q-5)&15] + h[(q-7)&15]); v += h[(q-6)&15] << 14; s->hr[c][s->wpos & 4095] = v >> 3;
            s->ul[c] += v >> 6; if ((s->wpos & 7) == 7) { int32_t *l = s->hl[c]; l[s->lw & 15] = s->ul[c]; int32_t t = 0; for (int k = 0; k < 16; k++) t += MH(l[(s->lw - k) & 15], LP[k]); s->lr[c][s->lw & 1023] = t << 1; s->ul[c] = 0; } }
        s->hi_ += 2; if ((s->wpos & 7) == 7) s->lw++; s->wpos++; }
    s->n++;
}
void planned_pull(S *s, int16_t *out)
{
    if (!(s->o & 511)) { frame(s, s->hr[0], 4095, s->p / 2, 256, 10, WIN10, s->Rr, s->Ri, s->pA, s->oh[0], 1024, s->oph, 1); }
    if ((s->o & 1023) == 256) frame(s, s->lr[0], 1023, s->p / 16, 64, 8, WIN8, s->lRr, s->lRi, s->plA, s->ol[0], 256, s->opl, 0);
    for (int i = 0; i < HOP; i += 2) for (int c = 0; c < 2; c++) {     /* back to full rate, bass by straight lines */
        int j = (s->oph + ((s->o & 511) + i) / 2) & 1023, m = (s->o + i) & 1023; int32_t *u = s->up[c]; int q = (s->o + i) / 2; u[q & 15] = s->oh[c][j]; s->oh[c][j] = 0;
        int32_t v = MH(u[q&15] + u[(q-7)&15], HB[0] << 16) + MH(u[(q-1)&15] + u[(q-6)&15], HB[1] << 16) + MH(u[(q-2)&15] + u[(q-5)&15], HB[2] << 16) + MH(u[(q-3)&15] + u[(q-4)&15], HB[3] << 16);
        int a = (s->opl + (m >> 4)) & 255; int32_t f = (m & 15) << 27, lo = s->ol[c][a], hi = s->ol[c][(a+1)&255], b = lo + (MH(hi - lo, f) << 1), t = (u[(q-3)&15] >> 4) + b, t2 = (v << 1) + b; t >>= 6; t2 >>= 6;
        out[2*i+c] = t > 32767 ? 32767 : t < -32768 ? -32768 : t; out[2*i+2+c] = t2 > 32767 ? 32767 : t2 < -32768 ? -32768 : t2; }
    s->o += HOP; if (!(s->o & 511)) s->oph += 256; if (!(s->o & 1023)) { for (int i = 0; i < 64; i++) s->ol[0][(s->opl + i) & 255] = s->ol[1][(s->opl + i) & 255] = 0; s->opl += 64; }
    s->pf += (s->rate & 65535) * HOP; s->p += (s->rate >> 16) * HOP + (s->pf >> 16); s->pf &= 65535;
}
