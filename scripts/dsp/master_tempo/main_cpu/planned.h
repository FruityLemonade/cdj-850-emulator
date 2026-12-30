/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef PLANNED_H
#define PLANNED_H
#include <stdint.h>
#include "tables.h"
enum { HOP = 128, LAG = 8, NL = 176, LMIN = 88, PLAN = 15, STEP = 64, BOX = 20, RING = 8192, RM = RING - 1 };
#define WIN(b) ((b) ? 3 : 7)
typedef struct { int32_t s1, s2, s3; int16_t d[BOX][3]; } Box;
typedef struct { int32_t b1, b2; } Lag;
typedef struct {
    int n, na, p, o, last, fi, Fl, Fh, pL, ch, cl, bi, khint, jumps, jump; int32_t d, g, g1; uint32_t evals;
    int non, oi, on[32], merged, det_skip[2];
    uint32_t e[2][64], pre[2], pk[2], nov[2][16], eb[3][64], ew[3], es[3][64], hold[3], pkh[3][64];
    uint32_t tb0, tb1, tb2, told[3], low[64]; int32_t f[6][4], was;
    int16_t b0[512], b1[1024], b2[1024]; uint32_t pb0[512], pb1[1024], pb2[1024];
    int32_t w0[NL / 2 + 1], d0[7][NL / 2 + 1]; Lag wl[NL], dl[3][NL];
    uint16_t m[64][NL]; Box box[2];
    int16_t x[2 * RING] __attribute__((aligned(4))), lo[RING / 2], mid[RING];
} Planned;
void planned_init(Planned *, int32_t rate_m1_q16);
void planned_rate(Planned *, int32_t rate_m1_q16);
int planned_need(const Planned *);
void planned_push(Planned *, const int16_t *in);
void planned_pull(Planned *, int16_t *out);
#endif
