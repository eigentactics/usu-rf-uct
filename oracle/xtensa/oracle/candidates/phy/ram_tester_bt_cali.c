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
extern void bt_txpwr_freq(uint8_t *table);

void ram_tester_bt_cali(const uint8_t *delta)
{
    int i;

    for (i = 0; i < 3; i++) {
        phy_param[0x179 + i] = (uint8_t)(phy_param[0x179 + i] + delta[i]);
    }
    SLOT(0x270, void (*)(uint32_t))(0);
    bt_txpwr_freq(phy_param + 0x179);
}
