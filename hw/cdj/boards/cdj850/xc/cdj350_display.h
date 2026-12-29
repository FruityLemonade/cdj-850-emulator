/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef CDJ350_DISPLAY_H
#define CDJ350_DISPLAY_H

#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include "panel_wire.h"

#define CDJ350_FL_CELLS 13

typedef struct Cdj350Display {
    char rows[2][17];
    uint8_t segments[6][6];
    /* The glass itself: 5x7 dots a cell, drawn by MAIN (text, phase meter). */
    uint8_t cells[2][CDJ350_FL_CELLS][5];
} Cdj350Display;

/* Bit of dot (x, y) in a cell, from the top left. MAIN packs 5 bits a dot
 * row, bottom row first, bit 0 the right dot (font at 0x0C13EB3A). */
static inline bool cdj350_cell_dot(const uint8_t cell[5], unsigned x, unsigned y)
{
    unsigned bit = (6 - y) * 5 + 4 - x;

    return cell[bit >> 3] >> (bit & 7) & 1;
}

/* Copy the cells of indicator page 1..6 out of its two frames; true if one
 * changed. The packer (0x0C069058) puts five cells in pages 1 and 2 and four
 * in the others, rows alternating, 5 bytes each at slot bytes 1, 6, 11, 17
 * and 22. */
static inline bool cdj350_cells_feed(Cdj350Display *s, unsigned page,
                                     const uint8_t tx[][PANEL_FRAME_LEN])
{
    static const uint8_t offsets[] = { 1, 6, 11, 17, 22 };
    unsigned first = page <= 2 ? (page - 1) * 5 : 10 + (page - 3) * 4;
    bool changed = false;

    for (unsigned i = 0; i < (page <= 2 ? 5 : 4); i++) {
        uint8_t *cell = s->cells[(first + i) % 2][(first + i) / 2];
        const uint8_t *wire = &tx[offsets[i] / PANEL_FRAME_LEN]
                                 [offsets[i] % PANEL_FRAME_LEN];

        if (memcmp(cell, wire, 5)) {
            memcpy(cell, wire, 5);
            changed = true;
        }
    }
    return changed;
}

/* Return the indicator page number, or zero for a non-indicator pair. */
static inline unsigned cdj350_display_page(const uint8_t tx[][PANEL_FRAME_LEN])
{
    unsigned first = tx[0][0];

    if ((first & 0x0f) == 1 && first >= 0x11 && first <= 0x61 &&
        tx[1][0] == first + 1 && !tx[1][13] && !tx[1][14] && !tx[1][15]) {
        return first >> 4;
    }
    return 0;
}

static inline bool cdj350_indicator_valid(const uint8_t tx[][PANEL_FRAME_LEN])
{
    uint8_t sum = 0;

    /* MAIN sums slot bytes 0..27 modulo 256 and stores it in byte 28. */
    for (unsigned i = 0; i < PANEL_FRAME_LEN; i++) {
        sum += tx[0][i];
    }
    for (unsigned i = 0; i < 12; i++) {
        sum += tx[1][i];
    }
    return sum == tx[1][12];
}

static inline bool cdj350_display_feed(Cdj350Display *s,
                                      const uint8_t tx[][PANEL_FRAME_LEN])
{
    unsigned page = cdj350_display_page(tx);
    char rows[2][17] = { 0 };

    if (page) {
        /* The decoded segment groups are in frame 2 bytes 6..11. */
        uint8_t *segments = s->segments[page - 1];
        const uint8_t *payload = &tx[1][6];
        bool changed;

        if (!cdj350_indicator_valid(tx)) {
            return false;
        }
        changed = cdj350_cells_feed(s, page, tx);
        if (memcmp(segments, payload, sizeof(s->segments[0]))) {
            memcpy(segments, payload, sizeof(s->segments[0]));
            changed = true;
        }
        return changed;
    }

    for (unsigned row = 0; row < 2; row++) {
        for (unsigned col = 0; col < PANEL_FRAME_LEN; col++) {
            uint8_t c = tx[row][col];

            if (c == 0 || c == 0x0a) {
                rows[row][col] = ' ';
            } else if (c == 0x81 || c == 0x82) {
                rows[row][col] = c == 0x81 ? '>' : '<';
            } else if (c >= 0x20 && c < 0x7f) {
                rows[row][col] = c;
            } else {
                /* Out-of-step transactions can contain half an indicator. */
                return false;
            }
        }
    }
    if (!memcmp(s->rows, rows, sizeof(rows))) {
        return false;
    }
    memcpy(s->rows, rows, sizeof(rows));
    return true;
}

#endif
