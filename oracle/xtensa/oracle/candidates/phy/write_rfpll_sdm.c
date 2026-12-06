/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*write_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

/* the retail body returns with a2 still holding the address of the last function it called through the table */
uint32_t write_rfpll_sdm(const uint8_t *sdm)
{
    write_fn last;

    SLOT(0x190, write_fn)(99, 1, 0, 7);
    SLOT(0x190, write_fn)(99, 1, 3, sdm[0]);
    SLOT(0x190, write_fn)(99, 1, 4, sdm[1]);
    SLOT(0x190, write_fn)(99, 1, 5, sdm[2]);
    last = SLOT(0x190, write_fn);
    last(99, 1, 0, 23);
    return (uint32_t)last;
}
