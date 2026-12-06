/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

uint64_t hal_mac_tsf_get_time(uint32_t selector)
{
    volatile uint32_t *const control = &WIFI_MAC_REG32(WIFI_TSF_CTRL_REG);
    volatile uint32_t *const tsf_low = &WIFI_MAC_REG32(WIFI_TSF_VALUE_LO_REG);
    volatile uint32_t *const tsf_high = &WIFI_MAC_REG32(WIFI_TSF_VALUE_HI_REG);
    uint32_t high = 0;
    uint32_t low;
    uint32_t mask;

    if (selector > 1u)
        return 0;

    mask = (selector == 0u) ? WIFI_TSF_CTRL_READ(1)
                            : WIFI_TSF_CTRL_READ(2);
    *control = *control | mask;

    if (selector == 1u)
        high = *tsf_high;
    low = *tsf_low;

    *control = *control & ~mask;

    return ((uint64_t)high << 32) | low;
}
