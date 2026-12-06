/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern uint64_t phy_corr_get_pwr(void);

typedef void (*phy_corr_hook_t)(uint32_t, uint32_t);

uint32_t phy_corr_pwr_sum(uint32_t tone)
{
    uint64_t sum = 0;

    start_tx_tone_step(1, tone, 0, 0, 0, 0);

    for (unsigned i = 0; i < 8; ++i) {
        ((phy_corr_hook_t)g_phyFuns[65])(1, 4095);

        uint64_t power = phy_corr_get_pwr();
        sum += power;

        ((phy_corr_hook_t)g_phyFuns[66])((uint32_t)sum,
                                        (uint32_t)(power >> 32));
    }

    start_tx_tone_step(0, tone, 0, 0, 0, 0);

    return (uint32_t)(sum >> 8);
}
