/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*PhyFunction)(void);
typedef uint32_t (*ReadPllStatus)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

extern PhyFunction *g_phyFuns;
extern void ets_delay_us(uint32_t usec);
extern void phy_printf(const char *format, ...);

void wait_rfpll_cal_end(void)
{
    for (unsigned int attempt = 0; attempt < 100; ++attempt) {
        ets_delay_us(20);
        ReadPllStatus read_status = (ReadPllStatus)g_phyFuns[0x194 / 4];
        if (read_status(98, 1, 7, 1, 1) != 0)
            return;
    }

    phy_printf("error: pll_cal exceeds 2ms!!!\n");
}
