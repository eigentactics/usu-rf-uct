/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_sta_igtk[2][40];
extern uint8_t s_ap_igtk[2][40];

void *ieee80211w_get_igtk_from_keyidx(uint32_t iface, uint32_t keyidx)
{
    if (keyidx != 4u && keyidx != 5u)
        return NULL;

    switch (iface) {
    case 0u:
        return s_sta_igtk[keyidx - 4u];
    case 1u:
        return s_ap_igtk[keyidx - 4u];
    default:
        return NULL;
    }
}
