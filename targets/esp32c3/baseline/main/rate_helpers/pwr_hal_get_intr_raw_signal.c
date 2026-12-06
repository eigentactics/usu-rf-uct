/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

uint32_t pwr_hal_get_intr_raw_signal(void)
{
    return WIFI_MAC_REG32(WIFI_MAC_PWR_INTR_RAW_REG);
}
