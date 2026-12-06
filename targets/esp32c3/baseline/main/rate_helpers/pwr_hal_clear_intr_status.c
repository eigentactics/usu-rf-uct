/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"

void pwr_hal_clear_intr_status(uint32_t status)
{
    WIFI_MAC_REG32(WIFI_MAC_PWR_INTR_CLEAR_REG) = status;
}
