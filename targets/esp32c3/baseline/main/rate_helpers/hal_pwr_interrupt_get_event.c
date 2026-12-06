/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

uint32_t hal_pwr_interrupt_get_event(void)
{
    return WIFI_MAC_REG32(WIFI_TSF_INT_ST_REG);
}
