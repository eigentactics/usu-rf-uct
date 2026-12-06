/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/hal_tsf.h"

int tsf_hal_get_tbtt_interval(uint32_t index, uint32_t *interval)
{
    if (index > 3u)
        return -1;
    if (interval == NULL)
        return 0;

    uint32_t value = WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(index));
    *interval = (value << WIFI_TSF_TU_SHIFT) &
                (WIFI_TSF_TBTT_INTERVAL_MASK << WIFI_TSF_TU_SHIFT);
    return 0;
}
