/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void phy_chan_dump_cfg(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t phy_chan_filt_set(uint32_t, uint32_t);

int ic_csi_set_config(void *config)
{
    const volatile unsigned char *cfg = config;
    volatile uint32_t *const reg0 = (volatile uint32_t *)(uintptr_t)0x60033100u;
    volatile uint32_t *const reg1 = (volatile uint32_t *)(uintptr_t)0x60033104u;
    const uint32_t mask = UINT32_C(0x20000000);

    uint32_t dump4 = cfg[2];
    uint32_t dump3 = cfg[1];
    uint32_t dump2 = cfg[0];
    uint32_t dump1 = cfg[6];
    uint32_t dump0 = cfg[5];
    phy_chan_dump_cfg(dump0, dump1, dump2, dump3, dump4);

    uint32_t filt1 = cfg[3];
    uint32_t filt0 = cfg[4];
    (void)phy_chan_filt_set(filt0, filt1);

    if (cfg[7] != 0) {
        *reg0 |= mask;
        *reg1 |= mask;
    } else {
        *reg0 &= ~mask;
        *reg1 &= ~mask;
    }

    return 0;
}
