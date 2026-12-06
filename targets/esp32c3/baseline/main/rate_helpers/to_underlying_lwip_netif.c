/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

__attribute__((naked))
uint32_t to_underlying_lwip_netif(void)
{
    __asm__("tail esp_netif_get_netif_impl");
}
