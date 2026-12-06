/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/mac_regs.h"

void hal_coex_pti_init(void)
{
    volatile uint32_t *const reg = &WIFI_MAC_REG32(WIFI_MAC_COEX_CONTROL_REG);
    uint32_t value = *reg;
    *reg = value | UINT32_C(2);
}
