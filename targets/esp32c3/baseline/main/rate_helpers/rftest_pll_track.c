/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern uint8_t phy_tx_pwr_track_en;
extern uint16_t track_temp_code;
extern void **g_phyFuns;

extern uint32_t rom1_tsens_temp_read(void);
extern uint32_t rftest_set_chan(uint32_t channel, uint32_t mode);

typedef uint16_t phy_halfword_t __attribute__((__may_alias__));
typedef uint32_t (*phy_track_fn)(int32_t);

uint32_t rftest_pll_track(void)
{
    uint32_t result = rom1_tsens_temp_read();
    volatile uint8_t *params = phy_param;
    uint8_t pll_enabled = params[156];
    uint8_t power_enabled = *(volatile uint8_t *)&phy_tx_pwr_track_en;

    if ((pll_enabled | power_enabled) != 0) {
        void **table = g_phyFuns;
        volatile phy_halfword_t *temp =
            (volatile phy_halfword_t *)(params + 146);
        volatile uint16_t *tracked = &track_temp_code;
        int32_t current = (int16_t)*temp;
        int32_t previous = (int16_t)*tracked;
        phy_track_fn track = (phy_track_fn)table[64];

        result = track(current - previous);
        if ((int32_t)result > 9) {
            uint32_t mode = params[500];
            uint32_t channel = params[498];
            result = rftest_set_chan(channel, mode);
            *tracked = *temp;
        }
    }

    return result;
}
