/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/osi_funcs.h"

extern uint8_t *g_wdev_last_desc_reset_ptr;

void wifi_reset_mac(void)
{
    g_osi_funcs_p->_wifi_reset_mac();
    *g_wdev_last_desc_reset_ptr = 1u;
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60033084u;
    *reg &= 0x7fffffffu;
}
