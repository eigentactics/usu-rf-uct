/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_tsf.h"

void hal_disable_softap_tsf(void)
{
    /* SoftAP is TSF index 1; retail clears bits 31:30 of its configuration. */
    WIFI_MAC_REG32(WIFI_TSF_CFG_REG(1)) &= UINT32_C(0x3fffffff);
}
