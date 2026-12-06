/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

void phy_rx_table_init(void)
{
    uint32_t i;

    phy_param[502] = 82;
    phy_param[501] = 76;
    for (i = 0; i < 82; i++) {
        SLOT(0x2c, void (*)(uint32_t, uint32_t, uint32_t))(0x00010080, 0x40200000, i);
    }
    SLOT(0x248, void (*)(void))();
    SLOT(0x4, void (*)(void))();
}
