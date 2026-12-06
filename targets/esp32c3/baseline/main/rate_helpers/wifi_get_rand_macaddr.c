/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/osi_funcs.h"

/* Random locally administered unicast MAC. */
void wifi_get_rand_macaddr(uint8_t *mac)
{
    g_osi_funcs_p->_get_random(mac, 6u);
    mac[0] = (uint8_t)((mac[0] & 0xfeu) | 0x02u);
}
