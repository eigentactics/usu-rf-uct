/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_pwr_interrupt_clr_event(uint32_t events)
{
    WIFI_MAC_REG32(WIFI_TSF_INT_CLR_REG) = events;
}
