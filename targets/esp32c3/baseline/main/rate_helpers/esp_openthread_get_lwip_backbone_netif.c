/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t _ZL7s_netif[];

uint32_t esp_openthread_get_lwip_backbone_netif(void)
{
    return (uint32_t)_ZL7s_netif[0]
         | ((uint32_t)_ZL7s_netif[1] << 8)
         | ((uint32_t)_ZL7s_netif[2] << 16)
         | ((uint32_t)_ZL7s_netif[3] << 24);
}
