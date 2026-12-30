/* SPDX-License-Identifier: GPL-2.0-or-later
 * "Planned splicing" (algs2.cand1) as a streaming integer stretcher for the MAIN CPU (SH7263, SH-2A, no FPU).
 * Same method and constants as new.py; the search is reorganised, not reduced:
 *  - each lag's match cost is worked out once per hop and kept, instead of once per look-ahead step
 *  - the planner stops as soon as any later splice beats the one possible now
 *  - outside a crossfade the output is the input, bit for bit
 * Prototype: runs on a PC and in sh2sim, not in firmware. */
#include <stdint.h>
#include <string.h>
#include "planned.h"
typedef int64_t i64; typedef uint32_t u32; typedef uint64_t u64;

typedef u32 __attribute__((may_alias)) frame;               /* left and right together */
static inline u32 mulhi(u32 a, u32 b) { return (u64)a * b >> 32; }
static inline int iabs(int a) { return a < 0 ? -a : a; }
static inline int clampi(int a, int lo, int hi) { return a < lo ? lo : a > hi ? hi : a; }
static inline int32_t mulh(int32_t a, int32_t b) { return (int64_t)a * b >> 32; }

/* sum of a[i]*b[i] over 8 or 16 values; the result fits 32 bits because the bands are kept to 14 bits */
#ifdef __sh__
#define M4 "mac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n\t"
#define DOT(name, macs) static inline int32_t name(const int16_t *a, const int16_t *b) \
    { int32_t r; __asm__("clrmac\n\t" macs "sts macl,%2" : "+r"(a), "+r"(b), "=r"(r) : : "mach", "macl", "memory"); return r; }
DOT(dot8, M4 M4) DOT(dot16, M4 M4 M4 M4)
#else
static inline int32_t dotn(const int16_t *a, const int16_t *b, int n) { int32_t r = 0; while (n--) r += *a++ * *b++; return r; }
#define dot8(a, b) dotn(a, b, 8)
#define dot16(a, b) dotn(a, b, 16)
#endif

/* second-order filters over n samples. c = gain (Q32), -a1 (Q30), -a2 (Q31); state x1 x2 y1 y2; samples Q12.
 * sg 1: numerator 1 2 1, -1: 1 -2 1, 0: 1 0 -1 */
static inline __attribute__((always_inline)) void sos(const int32_t *c, int32_t *s, const int32_t *x, int32_t *y, int n, int sg, int unity)
{
    int32_t x1 = s[0], x2 = s[1], y1 = s[2], y2 = s[3], g = c[0], a1 = c[1], a2 = c[2];
    for (int i = 0; i < n; i++) {
        int32_t v = *x++, z = sg > 0 ? v + 2 * x1 + x2 : v - 2 * x1 + x2;
        x2 = x1; x1 = v;
        v = (unity ? z : mulh(z, g)) + mulh(y1, a1) * 4 + mulh(y2, a2) * 2;
        y2 = y1; y1 = v; *y++ = v;
    }
    s[0] = x1; s[1] = x2; s[2] = y1; s[3] = y2;
}

void planned_rate(Planned *s, int32_t rate_m1_q16)   /* (speed - 1) * 65536 */
{
    s->g = rate_m1_q16 * HOP;                         /* drift gained per hop, frames, Q16 */
    s->g1 = rate_m1_q16;
}

void planned_init(Planned *s, int32_t rate_m1_q16)
{
    memset(s, 0, sizeof *s);
    s->last = -10000;
    for (int b = 0; b < 2; b++) s->det_skip[b] = 1;
    s->merged = -(1 << 28);
    planned_rate(s, rate_m1_q16);
}

/* attack detector: energy rise, low and high band */
static void attacks(Planned *s)
{
    int i = s->na - 10, hit = 0;                      /* newest hop whose peak test is complete */
    for (int b = 0; b < 2; b++) {
        static const uint8_t W[2] = { 6, 3 };
        int j = s->na - 6;                            /* newest hop with 6 hops behind it */
        if (j < 0) continue;
        u32 post = 0, pre = 0;
        for (int k = 0; k < W[b]; k++) post += s->e[b][(j + k) & 63];
        post /= W[b];
        s->pre[b] += j > 0 ? s->e[b][(j - 1) & 63] : 0; s->pre[b] -= j > 16 ? s->e[b][(j - 17) & 63] : 0;
        pre = s->pre[b] >> 4;
        s->pk[b] -= s->pk[b] / 667; if (post > s->pk[b]) s->pk[b] = post;
        u32 r = 0;
        if (post >= mulhi(s->pk[b], b ? 644245094u : 429496730u)) {
            post += 27; pre += 27;
            while (post >> 26) { post >>= 3; pre >>= 3; }
            r = (post << 6) / (pre | !pre);
        }
        s->nov[b][j & 15] = r;
        if (i < 1 || i < s->det_skip[b] || r == ~0u) continue;
        r = s->nov[b][i & 15];
        if (r <= 254) continue;
        int top = 1;
        for (int k = i - 3; k < i + 5; k++) if (k >= 0 && s->nov[b][k & 15] > r) top = 0;
        if (top) { hit = 1; s->det_skip[b] = i + 40; }
    }
    if (hit && i * STEP - s->merged >= 1323) { s->merged = i * STEP; s->on[s->non++ & 31] = i * STEP - 32; }
}

/* match cost per unit of mismatch: weight * 2^43 / energy. Quiet passages are scaled up by 2^8 first (*sh) */
static inline uint32_t recip(u32 wt, u32 u, int *sh)
{
    int e = 0;
    *sh = 0; if (u < 1 << 14) { if (u < 64) u = 64; u <<= 8; *sh = 8; }
    while (u >> 20) { u >>= 4; e += 4; }
    u32 q = wt / u;
    return e <= 14 ? q << (14 - e) : q >> (e - 14);
}

/* one hop of input */
void planned_push(Planned *s, const int16_t *in)
{
    int n = s->n++, base = n * HOP, at = base & RM; int32_t m[HOP], y0[HOP / 4], y1[HOP / 4], y2[HOP];
    {
        /* band split for the crossfade: three moving averages of 80 frames, done on every four frames added up */
        Box *b = s->box; int bi = s->bi; int16_t *x = s->x + 2 * at, *lo = s->lo + (at >> 1); const int16_t *p = in; int32_t *o = m;
        for (int i = 0; i < HOP / 4; i++) {
            int32_t v[2] = { 0, 0 };
            for (int k = 0; k < 4; k++) { int32_t l = p[0], q = p[1]; p += 2; x[0] = l; x[1] = q; x += 2; v[0] += l; v[1] += q; *o++ = (l + q) << 11; }   /* mono, Q12 */
            y0[i] = (v[0] + v[1]) << 9;
            for (int c = 0; c < 2; c++) {
                int16_t *d = b[c].d[bi]; int32_t t = v[c] >> 2, u;
                u = b[c].s1 += t - d[0]; d[0] = t; t = u >> 5;
                u = b[c].s2 += t - d[1]; d[1] = t; t = u >> 5;
                u = b[c].s3 += t - d[2]; d[2] = t;
                *lo++ = mulh(u, 549755814);                                        /* 1024 / 20^3 */
            }
            if (++bi == BOX) bi = 0;
        }
        s->bi = bi;
    }
    sos(F_MID, s->f[1], y0, y1, HOP / 4, 1, 0); sos(F_MID + 3, s->f[2], y1, y1, HOP / 4, -1, 1);
    sos(F_LOW, s->f[0], y0, y0, HOP / 4, 1, 0);
    sos(F_HIGH, s->f[3], m, y2, HOP, 1, 0); sos(F_HIGH + 3, s->f[4], y2, y2, HOP, -1, 1);
    sos(F_ATT_H, s->f[5], m, m, HOP, -1, 0);
    int16_t *mid = s->mid + at; const int32_t *yy = y2; int32_t was = s->was;
    for (int i = 0; i < HOP / 4; i++) {
        int32_t v = was, st = (y1[i] - was) >> 2; was = y1[i];
        for (int k = 0; k < 4; k++) { v += st; *mid++ = clampi((v + (*yy++ >> 8) * 179) >> 12, -32768, 32767); }
    }
    s->was = was;
    for (int i = 0; i < HOP;) {
        u32 el = 0, eh = 0;
        const int32_t *q = y0 + i / 4;
        for (int k = 0; k < STEP / 4; k++) { int32_t v = *q++ >> 12; el += (u32)(v * v) >> 6; }
        for (int k = 0; k < STEP; k++, i++) { int32_t v = m[i] >> 11; eh += (u32)(v * v) >> 8; }
        s->na++; s->e[0][(s->na - 1) & 63] = el; s->e[1][(s->na - 1) & 63] = eh; attacks(s);
    }
    /* bands for the matching, with running energies */
#define STORE(b, src, rate, step, len) { int k = (base / step) & (len - 1); int16_t *q = s->b + k; u32 *pq = s->p##b + k, t = s->t##b; \
        for (int i = 0; i < HOP / rate; i += step / rate) { int32_t v = src[i] >> 14; *q = q[len] = v; q++; *pq = pq[len] = t; pq++; t += v * v; } s->t##b = t; }
    STORE(b0, y0, 4, 16, 256) STORE(b1, y1, 4, 8, 512) STORE(b2, y2, 1, 8, 512)
    u32 tb[3] = { s->tb0, s->tb1, s->tb2 };
    for (int b = 0; b < 3; b++) {
        u32 e = (tb[b] - s->told[b]) >> 3; s->told[b] = tb[b];
        s->eb[b][n & 63] = e; s->ew[b] += e;
        int w = WIN(b); if (n >= w) s->ew[b] -= s->eb[b][(n - w) & 63];
        if (n >= w - 1) s->es[b][(n - w + 1) & 63] = s->ew[b];
        u32 g = s->hold[b]; g -= g / 167; if (e > g) g = e; s->hold[b] = g; s->pkh[b][n & 63] = g;
    }

    /* similarity of a hop with itself at every lag, summed over the 7 (low band) or 3 hops from hop a on */
    int a = n - 17; if (a < -6) return;
    u32 K[3][12], c0[NL / 2 + 1]; int sh[3][12];
    if (a >= 0) for (int b = 0; b < 3; b++) {
        static const u32 wt[3] = { 1u << 31, 3u << 28, 429496730 };        /* 4, 1.5, 0.8 in Q29 */
        u32 u0 = s->es[b][a & 63] + WIN(b) * (s->pkh[b][a & 63] / 10) + 1;
        for (int g = 0; g < 12; g++) K[b][g] = recip(wt[b], u0 + s->es[b][(a + g) & 63], &sh[b][g]);
    }
    {
        int h = a + 6; const int16_t *p = s->b0 + (h * 8 & 255), *q = p; const u32 *pe = s->pb0 + (a * 8 & 255);
        int32_t *w = s->w0, *d = s->d0[h % 7]; u32 ea = pe[56] - pe[0];
        for (int j = 0; j <= NL / 2; j++) {           /* low band: every second lag, the rest interpolated */
            int32_t v = dot8(p, q) >> 3, t = *w + v - *d; q++; *d++ = v; *w++ = t;
            if (a < 0) continue;
            int32_t S = ((ea >> 3) + ((pe[56] - pe[0]) >> 3)) - 2 * t + 8; pe++;          /* 8 covers the rounding */
            int g = (2 * j + 8) >> 4; c0[j] = mulhi((u32)S << sh[0][g], K[0][g]);
        }
    }
    int h = a + 2; if (h < 0) return;
    const int16_t *p1 = s->b1 + (h * 16 & 511), *q1 = p1, *p2 = s->b2 + (h * 16 & 511), *q2 = p2;
    const u32 *e1 = s->pb1 + (a * 16 & 511), *e2 = s->pb2 + (a * 16 & 511); u32 ea1 = (e1[48] - e1[0]) >> 3, ea2 = (e2[48] - e2[0]) >> 3;
    Lag *w = s->wl, *d = s->dl[h % 3]; uint16_t *o = s->m[a & 63]; u32 low = 65535;
    for (int j = 0, g = 0, left = 8; j < NL; j++) {
        int32_t v = dot16(p1, q1) >> 3, t1 = w->b1 + v - d->b1; d->b1 = v; w->b1 = t1; q1++;
        v = dot16(p2, q2) >> 3; int32_t t2 = w->b2 + v - d->b2; d->b2 = v; w->b2 = t2; q2++; w++; d++;
        if (a < 0) continue;
        int32_t S1 = ea1 + ((e1[48] - e1[0]) >> 3) - 2 * t1 + 8, S2 = ea2 + ((e2[48] - e2[0]) >> 3) - 2 * t2 + 8; e1++; e2++;
        u32 c = j & 1 ? (c0[j >> 1] + c0[(j >> 1) + 1]) >> 1 : c0[j >> 1];
        c += mulhi((u32)S1 << sh[1][g], K[1][g]) + mulhi((u32)S2 << sh[2][g], K[2][g]);
        if (!--left) { g++; left = 16; }
        if (c > 65535) c = 65535;
        *o++ = c; if (j >= LMIN / LAG && c < low) low = c;                 /* Q11 */
    }
    if (a >= 0) s->low[a & 63] = low;
}

/* costs in Q24; distances in frames, Q4 */
static inline u32 sq(int d) { d = iabs(d); if (d > 65535) d = 65535; return (u32)d * (u32)d; }
#define AL 28952u                     /* 0.0002 per ms2, times 1000 below */
#define C_AL(n) ((u32)(28952338u * (n)))   /* times n steps of 64 */
#define C_BE 2171425340u
#define CJ 5033165u
#define ATK (4u << 24)

typedef struct { int n, t[32]; u32 before[32]; int dt[32]; } Ahead;

/* cheapest splice at hop k below `best`; returns the lag through *lag */
static u32 best_at(Planned *s, const Ahead *A, int k, int d, u32 pre, u32 best, int *lag, int any)
{
    int pp = s->p + k * HOP, g = s->g >> 12, dk = d + (k * (s->g >> 4) >> 8), left = PLAN - k;
    int mid = left * g / 2, end = left * g; u32 cm = C_AL(2 * left);
    if (pre + CJ >= best) return best;
    for (int dir = 0; dir < 2; dir++) {
        u32 lm = s->low[pp >> 7 & 63];                       /* nothing in reach can be good enough? */
        if (dir) for (int i = LMIN; i < NL * LAG + HOP; i += HOP) { u32 v = s->low[(pp - i) >> 7 & 63]; if (v < lm || i == LMIN) lm = v; }
        if (pre + CJ + 3804u * LMIN + (lm << 13) >= best) continue;
        const uint16_t *row = s->m[pp >> 7 & 63];
        for (int j = LMIN / LAG; j < NL; j++) {
            int L = j * LAG, sg = dir ? -L : L, da = dk - sg * 16;
            if (dir) row = s->m[(pp - L) >> 7 & 63];
            u32 c = pre + CJ + 3804u * L + ((u32)row[j] << 13);
            if (c >= best) continue;
            if (iabs(da) > 14112 && iabs(da) > iabs(dk)) continue;
            c += mulhi(sq(da + mid), cm) + mulhi(sq(da + end), C_AL(12));
            if (c >= best) continue;
            int lo = dir ? pp - L : pp, hi = dir ? pp : pp + L;
            for (int r = 0; r < A->n; r++) {
                int t = A->t[r];
                if (t > hi + 176) c += mulhi(sq(A->dt[r] - sg * 16), C_BE);
                else if (t <= lo - 352) c += A->before[r];
                else c += ATK;
            }
            if (c < best) { best = c; *lag = sg; if (any) return best; }
        }
    }
    return best;
}

static int corr_q14(i64 c, i64 u) { while (u >> 30) { u >>= 1; c >>= 1; } return u ? (int)((c << 14 >> 8) / (int)((u >> 8) | 1)) : 0; }

/* low band at frame t: kept at a quarter of the rate, 28 1/8 values late */
static inline int low_at(const Planned *s, int t, int c)
{
    const int16_t *l = s->lo; int k = (t >> 2) + 28, f = 2 * (t & 3) + 1, a = l[2 * (k & RM / 4) + c], b = l[2 * ((k + 1) & RM / 4) + c];
    return a + ((b - a) * f >> 3);
}

static void splice(Planned *s, int bL)
{
    int p = s->p, L0 = bL, sh = -1; i64 bc = 0, bu = 1; int first = 1;
    for (int L = bL - LAG; L <= bL + LAG; L++) {        /* sample-accurate lag on the mid band */
        i64 c = 0, u = 1;
        for (int i = 0; i < 384; i += 2) { int a = s->mid[(p + i) & RM], b = s->mid[(p + L + i) & RM]; c += a * b; u += b * b; }
        if (sh < 0) for (sh = 0; u >> sh >= 1 << 19; sh++);
        c >>= sh; u >>= sh; u++;                         /* about 20 bits */
        i64 l = c * iabs((int)c) * bu, r = bc * iabs((int)bc) * u;
        if (first || l > r) { bc = c; bu = u; L0 = L; first = 0; }
    }
    int q = p + L0, B = L0 > 0 ? q : p, fmax = 1 << 30;
    for (int i = s->oi; i < s->non; i++) if (s->on[i & 31] > B) { fmax = s->on[i & 31] - B; break; }
    i64 c = 0, u = 0; const int16_t *x = s->x;
#define LOW2(i) (low_at(s, i, 0) + low_at(s, i, 1))
#define SUM(b, i) (b[2 * ((i) & RM)] + b[2 * ((i) & RM) + 1])
    for (int i = 0; i < 441; i += 2) {
        int a = (SUM(x, p + i) - LOW2(p + i)) >> 2, b = (SUM(x, q + i) - LOW2(q + i)) >> 2; c += a * b; u += a * a + b * b;
    }
    s->ch = clampi(corr_q14(2 * c, u), 0, 16384); c = u = 0;
    for (int i = 0; i < 661; i += 8) { int a = LOW2(p + i) >> 2, b = LOW2(q + i) >> 2; c += a * b; u += a * a + b * b; }
    s->cl = clampi(corr_q14(2 * c, u), -9830, 16384);
    int lim = fmax > 176 ? fmax : 176, f = 176 + 353 * clampi((s->ch - 8192) * 20 / 9, 0, 16384) / 16384;
    s->Fh = f < lim ? f : lim; lim = fmax + 88 > 176 ? fmax + 88 : 176; s->Fl = lim < 882 ? lim : 882;
    s->fi = 0; s->pL = L0; s->p = q; s->last = s->o; s->d -= L0 * 65536;
    s->jumps++; s->jump = L0;
}

static void plan(Planned *s)
{
    int p = s->p, d = s->d >> 12, g8 = s->g >> 4; Ahead A; A.n = 0; u32 none = 0, now; int lag = 0, x;
    for (int k = 0; k < PLAN; k++) none += mulhi(sq(d + (k * g8 >> 8)), C_AL(2));
    none += mulhi(sq(d + (PLAN * g8 >> 8)), C_AL(12));
    for (int i = s->oi; i < s->non; i++) {
        int t = s->on[i & 31]; if (t > p + PLAN * HOP + 1102) break;
        int dt = d + ((t - p) * (s->g1 >> 2) >> 10); A.t[A.n] = t; A.dt[A.n] = dt;
        A.before[A.n] = t > p ? mulhi(sq(dt), C_BE) : 0; none += A.before[A.n++];
    }
    now = best_at(s, &A, 0, d, 0, none, &lag, 0);
    s->evals++;
    if (now >= none) return;
    /* wait if any later splice is cheaper; try first where the last wait found one */
    u32 pre[PLAN + 1]; pre[0] = 0;
    for (int k = 0; k < PLAN; k++) pre[k + 1] = pre[k] + mulhi(sq(d + (k * g8 >> 8)), C_AL(2));
    int k0 = s->khint > 1 ? s->khint - 1 : 1;
    for (int i = 0; i < PLAN; i++) {
        int k = (k0 - 1 + i) % PLAN + 1; s->evals++;
        if (best_at(s, &A, k, d, pre[k], now, &x, 1) < now) { s->khint = k; return; }
    }
    s->khint = 0; splice(s, lag);
}

static int gain(int w, int c)                               /* 1/sqrt(w2 + (1-w)2 + 2w(1-w)c), all Q14 */
{
    u32 v = 16384 - (((i64)2 * w * (16384 - w) >> 14) * (16384 - c) >> 14), r = 0; v <<= 14;   /* sqrt gives Q14 */
    for (u32 b = 1u << 14; b; b >>= 1) if ((r | b) * (r | b) <= v) r |= b;
    return (1 << 28) / r;
}

int planned_need(const Planned *s) { return (s->p >> 7) + PLAN + 18; }   /* hops pushed before the next pull */

/* one hop of output */
void planned_pull(Planned *s, int16_t *out)
{
    while (s->oi < s->non && s->on[s->oi & 31] < s->p - 2646) s->oi++;
    int F = s->Fl > s->Fh ? s->Fl : s->Fh;
    if (s->fi >= F && s->o - s->last > 352 && s->p > 2646) { plan(s); F = s->Fl > s->Fh ? s->Fl : s->Fh; }
    int p = s->p;
    for (int i = 0; i < HOP; i += 8, p += 8) {
        if (s->fi >= F) { frame *o = (frame *)out; const frame *x = (const frame *)s->x; for (int k = 0; k < 8; k++) *o++ = x[(p + k) & RM]; out += 16; continue; }
        int c[2][4];
        for (int e = 0; e < 2; e++) {
            int fi = s->fi + 8 * e, wl = 16384, wh = 16384, gl = 16384, gh = 16384;
            if (fi < s->Fl) { wl = FADE[(fi * 256 + 128) / s->Fl]; gl = gain(wl, s->cl); }
            if (fi < s->Fh) { wh = FADE[(fi * 256 + 128) / s->Fh]; gh = gain(wh, s->ch); }
            int a = gl * wl >> 14, b = gl * (16384 - wl) >> 14, h = gh * wh >> 14, o = gh * (16384 - wh) >> 14;
            c[e][0] = h; c[e][1] = o; c[e][2] = a - h; c[e][3] = b - o;
        }
        for (int k = 0; k < 8; k++) {
            int a = 2 * ((p + k) & RM), b = 2 * ((p + k - s->pL) & RM);
            int g0 = c[0][0] + ((c[1][0] - c[0][0]) * k >> 3), g1 = c[0][1] + ((c[1][1] - c[0][1]) * k >> 3);
            int g2 = c[0][2] + ((c[1][2] - c[0][2]) * k >> 3), g3 = c[0][3] + ((c[1][3] - c[0][3]) * k >> 3);
            for (int h = 0; h < 2; h++) {
                int v = (g0 * s->x[a + h] >> 2) + (g1 * s->x[b + h] >> 2) + (g2 * low_at(s, p + k, h) >> 2) + (g3 * low_at(s, p + k - s->pL, h) >> 2);
                *out++ = clampi((v + 2048) >> 12, -32768, 32767);
            }
        }
        s->fi += 8;
    }
    s->p += HOP; s->o += HOP; s->d += s->g;
}
