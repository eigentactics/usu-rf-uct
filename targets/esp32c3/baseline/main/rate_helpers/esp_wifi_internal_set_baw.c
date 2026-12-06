/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

extern void wifi_log(int, int, int, const char *, ...);

int esp_wifi_internal_set_baw(uint32_t first, uint32_t second)
{
    g_wifi_menuconfig.tx_ba_win = (int)second;
    g_wifi_menuconfig.rx_ba_win = (int)first;
    wifi_log(1, 1, 3, "rx_ba_win=%d tx_ba_win=%d", first, second);
    return 0;
}
