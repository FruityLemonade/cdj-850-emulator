/* the drum part's own heavy steps, on real data: three attack detectors, the join search (coarse, then fine) and pasting with a fade.
 * Joins at fixed intervals, JOINS a second; the search area is the prototype's busiest (2.1 million steps a second at 14 joins).
 * The search is spread over the time until the next join. How many places the sound is really joined at is NOT modelled here. */
typedef struct { int16_t m[16384], l[16384], r[16384]; int w, jp; int32_t z[3][8]; uint32_t e[3], hist[3][64], pre[3], post[3], pk[3], hits; int32_t nj, src, base, c, bc, bl, bv, stage;
    int16_t d4[840], d2[2][240]; uint32_t e4[841], e2[2][241]; } D;
D DR;
#ifndef JOINS
#define JOINS 14
#endif
#define NC 33
#define TAPS 66
static inline int32_t dot(const int16_t *a, const int16_t *b, int n6)       /* sum of a*b over 6*n6 places */
{
#ifdef __sh__
    int32_t v; __asm__ volatile("clrmac\n1:\tmac.w @%1+,@%2+\n\tmac.w @%1+,@%2+\n\tmac.w @%1+,@%2+\n\tmac.w @%1+,@%2+\n\tmac.w @%1+,@%2+\n\tdt %3\n\tbf/s 1b\n\tmac.w @%1+,@%2+\n\tsts macl,%0" : "=r"(v), "+r"(a), "+r"(b), "+r"(n6) : : "macl", "mach", "t", "memory"); return v;
#else
    int32_t v = 0; for (int i = 0; i < 6 * n6; i++) v += a[i] * b[i]; return v;
#endif
}
static inline void better(D *d, int32_t v, uint32_t e, int c, int l) { if (v <= 0) return; int32_t q = (v >> 8) * 1024 / (int32_t)((e >> 9) | 1); if (q > d->bv) { d->bv = q; d->bc = c; d->bl = l; } }
static void search(D *d)
{
    if (d->stage == 1) { int s = d->base - 536; uint32_t e = 0; for (int i = 0; i < 840; i++) { int x = d->m[(s + 4 * i) & 16383] >> 4; d->d4[i] = x; d->e4[i] = e; e += x * x; } d->e4[840] = e; d->c = 0; d->bv = 0; d->stage = 2; return; }
    if (d->stage == 2) { for (int k = 0; k < 3 && d->c < NC; k++, d->c++) { int o = 134 + 16 * d->c; const int16_t *a = d->d4 + o; uint32_t ea = d->e4[o + TAPS] - d->e4[o];
            for (int l = 67; l < 134; l++) better(d, dot(a, a - l, TAPS / 6), ea + d->e4[o - l + TAPS] - d->e4[o - l], 64 * d->c, 4 * l); }
        if (d->c == NC) { d->stage = 3; d->c = 0; } return; }
    if (d->stage == 3) { int c0 = d->bc - 40, l0 = d->bl; int16_t A[132]; if (!d->c) { d->bv = 0; }
        static int fc, fl; if (!d->c) { fc = c0; fl = l0; } int c = fc + 8 * d->c, s = d->base + c; uint32_t ea = 0; for (int i = 0; i < 132; i++) { int x = d->m[(s + 2 * i) & 16383] >> 4; A[i] = x; ea += x * x; }
        for (int p = 0; p < 2; p++) { uint32_t e = 0; for (int i = 0; i < 136; i++) { int x = d->m[(s - fl - 4 + p + 2 * i) & 16383] >> 4; d->d2[p][i] = x; d->e2[p][i] = e; e += x * x; } d->e2[p][136] = e; }
        for (int j = 0; j < 7; j++) { int p = (j + 1) & 1, i = (j + 1) >> 1; better(d, dot(A, d->d2[p] + i, 22), ea + d->e2[p][i + 132] - d->e2[p][i], c, fl + 3 - j); }
        if (++d->c == 11) { d->stage = 0; d->src += d->bl; d->nj++; } }
}
static void drum(D *d, const int16_t *in)
{
    static const int32_t B[3][5] = { { 2100, 4200, 2100, -31900 * 32, 15600 * 32 }, { 520000, -1040000, 520000, -1000000, 480000 }, { 400000, -800000, 400000, -700000, 300000 } };
    for (int i = 0; i < HOP; i++) { int w = d->w++ & 16383; int32_t x = (in[2*i] + in[2*i+1]) >> 1; d->m[w] = x; d->l[w] = in[2*i]; d->r[w] = in[2*i+1]; x <<= 12;
        for (int b = 0; b < 3; b++) { int32_t *z = d->z[b]; const int32_t *c = B[b]; int32_t y = (MH(x, c[0] << 10) + z[0]) << 1; z[0] = MH(x, c[1] << 10) - MH(y, c[3] << 10) + z[1]; z[1] = MH(x, c[2] << 10) - MH(y, c[4] << 10); y >>= 2; d->e[b] += MH(y, y); }
        if ((i & 31) == 31) for (int b = 0; b < 3; b++) { uint32_t *h = d->hist[b]; int q = (d->w >> 5) & 63; static const int W[3] = { 12, 8, 6 }; h[q] = d->e[b]; d->e[b] = 0; d->post[b] += h[q] - h[(q - W[b]) & 63]; d->pre[b] += h[(q - W[b]) & 63] - h[(q - W[b] - 32) & 63]; d->pk[b] -= d->pk[b] >> 10; if (d->post[b] > d->pk[b]) d->pk[b] = d->post[b]; if (d->post[b] * 8 > d->pre[b] / 2 && d->post[b] > d->pk[b] >> 3) d->hits++; } }
    if (d->stage) search(d);
    d->jp += HOP * JOINS; if (d->jp >= 44100) { d->jp -= 44100; if (d->stage) d->hits += 1000000; d->base = d->w - 7000; d->stage = 1; }
}
