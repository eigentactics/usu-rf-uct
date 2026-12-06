/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

void hal_mac_rate_autoack_init(void)
{
    *(volatile uint32_t *)(uintptr_t)WIFI_MAC_RATE_AUTOACK_11N_REG = 0u;
    *(volatile uint32_t *)(uintptr_t)WIFI_MAC_RATE_AUTOACK_11B_REG = 0x19191919u;
}
