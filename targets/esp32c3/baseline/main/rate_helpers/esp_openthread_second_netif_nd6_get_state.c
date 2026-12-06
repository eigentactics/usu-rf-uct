/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_netif_ra_enabled[];

uint32_t esp_openthread_second_netif_nd6_get_state(void)
{
    return s_netif_ra_enabled[0];
}
