/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t s_sta_igtk_active_idx;
extern uint16_t s_ap_igtk_active_idx;

uint16_t ieee80211w_get_active_igtk_key_id(uint32_t iface)
{
    switch (iface) {
    case 0:
        return s_sta_igtk_active_idx;
    case 1:
        return s_ap_igtk_active_idx;
    default:
        return UINT16_MAX;
    }
}
