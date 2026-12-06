/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void hal_disable_extern_coex(void)
{
    COEX_REG(COEX_WIFI_MAC_EXT_COEX_REG) |= COEX_WIFI_MAC_EXT_COEX_OFF;
    COEX_REG(COEX_HW_EXT_COEX_CTRL_REG) &= ~1u;
}
