/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_le_v9_get_rxdone(uint32_t, uint32_t);
extern void rw_le_v9_rx_phyinfo(uint32_t, uint32_t,
                               uint32_t *, uint32_t *,
                               uint32_t *, uint32_t *);
extern int phy_printf(const char *, ...);

uint32_t rw_ble_rx_status_print(uint32_t addr, uint32_t arg)
{
    const volatile uint32_t *status =
        (const volatile uint32_t *)(uintptr_t)addr;
    uint32_t word0 = status[0];
    uint32_t word1 = status[1];

    uint32_t done = rw_le_v9_get_rxdone(addr, arg);
    if (done == 0 || (word0 & (UINT32_C(1) << 16)) != 0)
        return done;

    uint32_t info[4];
    rw_le_v9_rx_phyinfo(addr, arg, &info[0], &info[1], &info[2], &info[3]);

    unsigned int field = (unsigned int)((word0 >> 16) & 0x3ffu);
    int sample = (int)((word1 >> 16) & 0xffu);
    if (sample >= 128)
        sample -= 256;

    return (uint32_t)phy_printf("%3x %d\n", field, sample);
}
