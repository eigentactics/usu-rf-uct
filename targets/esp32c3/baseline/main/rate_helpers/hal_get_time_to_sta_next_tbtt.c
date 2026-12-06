/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"
#include "pp/pm.h"

extern void hal_get_sta_tsf(uint32_t *, uint32_t *);

typedef uint32_t aliased_uint32_t __attribute__((__may_alias__));

uint64_t hal_get_time_to_sta_next_tbtt(void)
{
    uint32_t beacon_reg = WIFI_MAC_REG32(WIFI_TSF_TBTT_REG(0));
    uint32_t tbtt = *(const volatile aliased_uint32_t *)&g_pm.next_tbtt;
    uint32_t tsf_low;
    uint32_t tsf_high;

    hal_get_sta_tsf(&tsf_low, &tsf_high);

    uint32_t interval = (beacon_reg & WIFI_TSF_TBTT_INTERVAL_MASK) << WIFI_TSF_TU_SHIFT;
    return (tbtt - tsf_low + interval) & 0x03ffffffu;
}
