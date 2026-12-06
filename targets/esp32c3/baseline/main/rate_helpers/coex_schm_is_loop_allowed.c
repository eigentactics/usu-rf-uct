/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* True when at least two of Wi-Fi, BLE/BT, external coex and 802.15.4 are active. */
int coex_schm_is_loop_allowed(void)
{
    uint8_t active = coex_schm_env.wifi_status != 0;

    if ((coex_schm_env.ble_status | coex_schm_env.bt_status) != 0)
        active++;
    if (coex_schm_env.external_coex_status != 0)
        active++;
    if (coex_schm_env.i154_status != 0)
        active++;

    return active >= 2;
}
