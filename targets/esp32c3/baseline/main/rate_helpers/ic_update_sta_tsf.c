/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

extern uint32_t hal_set_sta_tsf(uint32_t, uint32_t);

void ic_update_sta_tsf(uint32_t reference, uint32_t tsf_low, uint32_t tsf_high)
{
    uint32_t counter = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    uint32_t elapsed = counter - reference;
    uint32_t low = elapsed + tsf_low;
    uint32_t high = tsf_high + (uint32_t)(low < elapsed);

    (void)hal_set_sta_tsf(low, high);
}
