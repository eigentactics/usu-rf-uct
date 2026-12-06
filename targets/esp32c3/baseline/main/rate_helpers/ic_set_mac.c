/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/if_hwctrl.h"

extern void wifi_log(int, int, int, const char *, ...);
extern uint32_t hal_mac_set_addr(uint32_t, uint32_t);

void ic_set_mac(uint32_t ifx, void *mac)
{
    if (ifx > 3u) {
        wifi_log(1, 1, 1, "ic_set_mac: invalid interface index %d (max %d)", (int)ifx, 3);
        return;
    }

    (void)hal_mac_set_addr(ifx, (uint32_t)(uintptr_t)mac);
    (void)memcpy(if_ctrl[ifx].mac, mac, sizeof if_ctrl[ifx].mac);
}
