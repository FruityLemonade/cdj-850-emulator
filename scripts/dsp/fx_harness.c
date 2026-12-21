/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Standalone run of a CDJ DSP56371 program in the emulator's DSP core.
 * usage: fx <seg1> <seg2> <seg3> <seg4> <word0_lo16_hex> <top8_hex> <secs> <out.raw> [850]
 * Segments are raw SHI boot frames (BE header + BE words).
 * Input: 1 kHz sine (or FX_SRC=1 beat), fed like the CDJ-400 FPGA or, with 850,
 * like CDJ-850 MAIN. FX_GATE_MS toggles word-0 bit 14 (TRANS gate) on a free
 * clock; FX_GATE_BEAT_MS + FX_GATE_DIV lock it to the fed position (beat grid
 * with beat 0 at sample 0); FX_CMD_SLOTS sets the command interval. FX_W0_SEQ
 * (hex words, comma separated) replaces word 0's low half, one word per command,
 * from the FX_W0_SEQ_FROM'th second on (0 before it). See README.md. */
#include "dsp56300.c"   /* hw/cdj/common, via -I */
#include <math.h>
static int src_beat; static unsigned long src_n;
static int src_noise;
static int16_t src_next(double *ph)
{
    if (src_noise) {   /* FX_SRC=2: white noise, never repeats (measures repeat lengths) */
        static uint32_t r = 1;
        r = r * 1664525u + 1013904223u;
        return (int16_t)((int32_t)(r >> 16) - 32768) / 2;
    }
    if (!src_beat) { int16_t v = (int16_t)(16384 * sin(*ph)); *ph += 2 * M_PI * 1000.0 / 44100.0; return v; }
    double t = src_n / 44100.0, b = fmod(t, 0.5), e = fmod(t, 0.25);
    double kick = sin(2 * M_PI * (50 + 120 * exp(-b * 30)) * b) * exp(-b * 8);
    unsigned r = (unsigned)(src_n * 1103515245u + 12345u);
    double hat = ((r >> 9) & 0xffff) / 32768.0 - 1.0; hat *= (e > 0.125 ? exp(-(e - 0.125) * 60) : 0) * 0.25;
    double saw = 0; double f[3] = { 220, 277.18, 329.63 };
    for (int k = 0; k < 3; k++) saw += 2 * fmod(t * f[k], 1.0) - 1;
    src_n++;
    double v = 0.45 * kick + hat + 0.12 * saw;
    return (int16_t)(v * 26000);
}

/* FX_LOOP_MS=<ms>: from 1 s on, replay the <ms> of source that followed 1 s,
 * as CDJ-400 MAIN does for ROLL from its roll buffer (0x31EE8140). */
static int16_t *loop_buf; static unsigned long loop_len, loop_have, loop_pos, feed_n;
static int16_t feed_next(double *ph)
{
    if (loop_len && feed_n++ >= 44100) {
        if (loop_have < loop_len) { int16_t v = src_next(ph); loop_buf[loop_have++] = v; return v; }
        int16_t v = loop_buf[loop_pos]; if (++loop_pos == loop_len) loop_pos = 0; return v;
    }
    return src_next(ph);
}

static FILE *out;
static unsigned long nout;
static FILE *xlog; static double xlog_from;
static void xlog_frame(void)
{   /* FX_XLOG=<file>:<from s>: per output frame, X:$04 X:$1D X:$29 X:$2A X:$1E X:$1F X:$0D Y:$2B Y:$1C Y:$22 */
    if (!xlog || nout < xlog_from * 44100 || nout > xlog_from * 44100 + 8820) return;
    Dsp56300 *d = dsp;
    fprintf(xlog, "%lu %06x %06x %06x %06x %06x %06x %06x %06x %06x %06x\n", nout, d->x[4], d->x[0x1d], d->x[0x29], d->x[0x2a], d->x[0x1e], d->x[0x1f],
            d->x[0x0d], d->y[0x2b], d->y[0x1c], d->y[0x22]);
}
static void cdj_host_audio_put(CdjHostAudio *a, int16_t l, int16_t r)
{
    xlog_frame();
    int16_t s[2] = { l, r };
    fwrite(s, 2, 2, out);
    nout++;
}

static bool dreq, play = true;
static int dreq_falls; static void set_dreq(void *o, bool l) { if (dreq && !l) dreq_falls++; dreq = l; }
static bool get_dreq(void *o) { return dreq; }
static bool play_held(void *o) { return play; }

static Dsp56300BoardOps ops = {
    .label = "fx", .voice = "fx", .vmstate_name = "fx",
    .default_idle_pc = 0, .slot_budget = 384, .fx_slot_budget = 2048, .esai1_rx0_valid = true,
    .set_dspdreq = set_dreq, .get_dspdreq = get_dreq, .is_play_held = play_held,
};

static void run(unsigned slots)
{
    for (unsigned i = 0; i < slots; i++) dsp_run_slot(dsp);
}

static void send_seg(const char *path)
{
    FILE *f = fopen(path, "rb");
    uint8_t buf[16384];
    size_t n = fread(buf, 1, sizeof buf, f);
    fclose(f);
    dsp56300_shi_cs(true);
    for (size_t i = 0; i < n; i++) {
        dsp56300_shi_tx(buf[i]);
        if ((i & 63) == 63) run(1);
    }
    dsp56300_shi_cs(false);
    run(4000);
}

static uint32_t cmd_rx[2];
static void send_cmd(uint32_t w0, uint32_t w1)
{
    uint8_t b[6] = { w0 >> 16, w0 >> 8, w0, w1 >> 16, w1 >> 8, w1 };
    uint8_t r[6];
    dsp56300_shi_cs(true);
    for (int i = 0; i < 6; i++) { r[i] = dsp56300_shi_rx(); dsp56300_shi_tx(b[i]); }
    dsp56300_shi_cs(false);
    cmd_rx[0] = r[0] << 16 | r[1] << 8 | r[2];
    cmd_rx[1] = r[3] << 16 | r[4] << 8 | r[5];
}

int main(int argc, char **argv)
{
    uint32_t lo = strtoul(argv[5], 0, 16), top = strtoul(argv[6], 0, 16);
    double secs = atof(argv[7]);
    if (getenv("FX_XLOG")) { char f[512]; double t = 0; if (sscanf(getenv("FX_XLOG"), "%511[^:]:%lf", f, &t) >= 1) { xlog = fopen(f, "w"); xlog_from = t; } }
    int trace_m = getenv("FX_TRACE_M") != NULL;
    int feed_fast = getenv("FX_FEED_FAST") != NULL;   /* feed on DSPDREQ alone, as the FPGA does */ static uint32_t mseen[8][16]; static int mseen_n[8];
    out = fopen(argv[8], "wb");
    src_beat = getenv("FX_SRC") != NULL;
    src_noise = src_beat && atoi(getenv("FX_SRC")) == 2;
    if (getenv("FX_LOOP_MS")) { loop_len = (unsigned long)(atof(getenv("FX_LOOP_MS")) * 44.1); loop_buf = calloc(loop_len + 1, 2); }
    const char *ge = getenv("FX_GATE_MS"), *ce = getenv("FX_CMD_SLOTS");
    double gate_ms = ge ? atof(ge) : 0;
    const char *be = getenv("FX_GATE_BEAT_MS"), *de = getenv("FX_GATE_DIV");
    double beat_ms = be ? atof(be) : 0, gate_div = de ? atof(de) : 1;
    if (gate_div <= 0) gate_div = 1;
    unsigned long cmd_every = ce ? strtoul(ce, 0, 0) : 512;
    if (!cmd_every) cmd_every = 512;
    uint32_t seq[16]; unsigned nseq = 0, iseq = 0;   /* FX_W0_SEQ */
    if (getenv("FX_W0_SEQ")) {
        const char *p = getenv("FX_W0_SEQ"); char *e;
        while (nseq < 16) { seq[nseq] = strtoul(p, &e, 16); if (e == p) break; nseq++; if (*e != ',') break; p = e + 1; }
    }
    double seq_from = getenv("FX_W0_SEQ_FROM") ? atof(getenv("FX_W0_SEQ_FROM")) : 0;
    int m850 = argc > 9 && !strcmp(argv[9], "850");
    if (m850) { ops.esai1_rx0_valid = false; ops.slot_budget = 1024; ops.esai_rx_master = true; }
    long feed_lat = getenv("FX_FEED_LAT") ? atol(getenv("FX_FEED_LAT")) : 0;   /* slots MAIN takes to answer DSPDREQ */
    dsp56300_init_ops(&ops);

    for (int s = 1; s <= 4; s++) send_seg(argv[s]);
    fprintf(stderr, "booted: pc=%06x boot_state=%d halted=%d\n", dsp->pc, dsp->boot_state, dsp->halted);
    nout = 0;
    double ph = 0;
    unsigned long total = (unsigned long)(secs * 44100 * 2);   /* slots: 2 per frame */
    unsigned long fed = 0;
    for (unsigned long slot = 0; slot < total; slot++) {
        if ((slot % cmd_every) == 0) {
            uint32_t l2 = lo;
            if (nseq) l2 = slot >= seq_from * 88200 ? seq[iseq++ % nseq] : 0;
            if (beat_ms > 0) {   /* beat-locked TRANS: gate from the feeder position */
                double tsrc = fed / 44.1, per = beat_ms / gate_div, gph = fmod(tsrc, per);
                l2 = (lo & ~0x4000u) | (gph >= per / 2 ? 0x4000u : 0);
            } else if (gate_ms > 0) {   /* TRANS: toggle word-0 bit 14 every gate_ms (CDJ-400 0x3101c800) */
                double t = slot / 88.2;   /* ms */
                l2 = (lo & ~0x4000u) | ((((unsigned long)(t / gate_ms)) & 1) ? 0x4000u : 0);
                static uint32_t prev_l2 = ~0u;
                if (getenv("FX_GATE_LOG") && l2 != prev_l2)
                    fprintf(stderr, "gate %s at out=%lu fed=%lu\n", (l2 & 0x4000u) ? "mute" : "open", nout, fed);
                prev_l2 = l2;
            }
            if (getenv("FX_RAMP")) {   /* depth 0 -> ff -> 0, effect on after 1 s */
                double t = slot / 88200.0, T = secs - 1.0;
                if (t < 1.0) l2 = 0; else { double u = (t - 1.0) / T; unsigned dep = (unsigned)(255 * (u < 0.5 ? 2 * u : 2 - 2 * u)); l2 = (lo & 0xff00) | dep; }
            }
            uint32_t w0 = (top << 16) | (l2 & 0xdfff);
            send_cmd(w0, getenv("FX_W1") ? (uint32_t)strtoul(getenv("FX_W1"), 0, 16) : 0x080000);
        }
        if (m850) {
            /* MAIN: one 45-long block per channel per DSPDREQ falling edge, sent
             * as 90 16-bit serial words (low half first): 0,0,0,HDR,84 samples,0,0 */
            static int16_t blk[84]; static long wait = -1;
            if (dreq_falls && wait < 0) { dreq_falls = 0; wait = feed_lat; }
            if (wait > 0) { wait--; }
            else if (wait == 0) {
                wait = -1;
                for (int k = 0; k < 84; k++) { blk[k] = feed_next(&ph); }
                fed += 84;
                /* the core takes the words at the rate its RCCR sets */
                for (int pos = 0; pos < 90; pos++) {
                    uint32_t r = 0, l = 0;
                    if (pos == 3) { r = 0xCE5C; l = 0xCA5A; }
                    else if (pos > 3 && pos < 88) { r = l = (uint16_t)blk[pos - 4]; }
                    dsp56300_esai_rx_push_pair(true, r << 8, true, l << 8);
                }
            }
        } else
        /* FPGA: feed while DSPDREQ is low, keep RX below 96, ahead of output */
        if (!dreq && dsp56300_esai_rx_count(0) < 96 && (feed_fast || fed < nout + 4096)) {
            uint32_t w[4];
            for (int k = 0; k < 2; k++) {
                int16_t v = feed_next(&ph);
                w[2 * k] = ((uint32_t)(uint16_t)v) << 8;
                w[2 * k + 1] = ((uint32_t)(uint16_t)v) << 8;
                fed++;
            }
            dsp56300_esai_rx_push_quad(0x0f, w[0], w[1], w[2], w[3]);
        }
        dsp_run_slot(dsp);
        if (trace_m) {   /* FX_TRACE_M: distinct values each M register takes */
            for (int i = 0; i < 8; i++) {
                int k; for (k = 0; k < mseen_n[i] && mseen[i][k] != dsp->m[i]; k++) {}
                if (k == mseen_n[i] && k < 16) mseen[i][mseen_n[i]++] = dsp->m[i];
            }
        }
    }
    if (trace_m)
        for (int i = 0; i < 8; i++) {
            fprintf(stderr, "m%d:", i);
            for (int k = 0; k < mseen_n[i]; k++) fprintf(stderr, " %06x", mseen[i][k]);
            fprintf(stderr, "\n");
        }
    fprintf(stderr, "out frames=%lu fed=%lu last reply=%06x %06x pc=%06x\n", nout, fed, cmd_rx[0], cmd_rx[1], dsp->pc);
    if (getenv("FX_DUMP_Y")) {   /* FX_DUMP_Y=addr:count (hex): Y memory after the run */
        unsigned a = 0, c = 0;
        sscanf(getenv("FX_DUMP_Y"), "%x:%x", &a, &c);
        for (unsigned i = 0; i < c; i++)
            fprintf(stderr, "Y:%04x %06x\n", a + i, dsp->y[a + i]);
    }
    fclose(out);
    return 0;
}
