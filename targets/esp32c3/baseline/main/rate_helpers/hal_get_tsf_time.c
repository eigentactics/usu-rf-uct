/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

uint64_t hal_get_tsf_time(uint32_t selector)
{
    volatile uint32_t *const control = &WIFI_MAC_REG32(WIFI_TSF_CTRL_REG);
    volatile uint32_t *const tsf_high = &WIFI_MAC_REG32(WIFI_TSF_VALUE_HI_REG);
    volatile uint32_t *const tsf_low = &WIFI_MAC_REG32(WIFI_TSF_VALUE_LO_REG);

    uint32_t value = *control;
    const uint32_t mask = selector == 0U ? WIFI_TSF_CTRL_READ(0)
                                         : WIFI_TSF_CTRL_READ(1);
    *control = value | mask;

    const uint32_t high = *tsf_high;
    const uint32_t low = *tsf_low;

    value = *control;
    *control = value & ~mask;

    return ((uint64_t)high << 32) | low;
}
