/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_mac_tsf_set_time(uint32_t index, uint32_t low, uint32_t high)
{
    if (index != 1u)
        return;

    WIFI_MAC_REG32(WIFI_TSF_LOAD_LO_REG) = low;
    WIFI_MAC_REG32(WIFI_TSF_LOAD_HI_REG) = high;

    volatile uint32_t *control = &WIFI_MAC_REG32(WIFI_TSF_CTRL_REG);
    uint32_t value = *control;
    *control = value | WIFI_TSF_CTRL_LOAD(1);
}
