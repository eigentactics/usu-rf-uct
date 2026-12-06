/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "btdm/variant.h"

extern uint16_t g_ble_con_interval_min;
#if !BTDM_FLASH_VARIANT
extern void **r_ip_funcs_p;
extern uint8_t r_llc_con_upd_param_in_range_hack[];
#endif

uint32_t ble_min_conn_interval_enable(uint32_t interval)
{
    g_ble_con_interval_min = (uint16_t)interval;
#if !BTDM_FLASH_VARIANT
    /* The IRAM build also patches the ROM table; the flash build calls the
       flash copy directly and only records the interval. */
    r_ip_funcs_p[1512 / sizeof(void *)] = r_llc_con_upd_param_in_range_hack;
#endif
    return interval;
}
