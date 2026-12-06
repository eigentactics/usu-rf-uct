/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void ets_delay_us(uint32_t us);
extern int phy_printf(const char *format, ...);
typedef uint32_t (*read_mask_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

void wait_rfpll_cal_end(void)
{
    uint8_t i = 0;

    do {
        ets_delay_us(20);
        if (SLOT(0x194, read_mask_fn)(98, 1, 7, 1, 1) != 0) {
            return;
        }
        if (i == 99) {
            phy_printf("error: pll_cal exceeds 2ms!!!\n");
        }
        i++;
    } while (i != 100);
}
