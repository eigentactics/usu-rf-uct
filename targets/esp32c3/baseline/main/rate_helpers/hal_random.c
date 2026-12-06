/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

uint32_t hal_random(void)
{
    return WIFI_MAC_REG32(WIFI_MAC_RANDOM_REG);
}
