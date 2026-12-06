/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

uint32_t pm_get_tx_blocks_retention_mask(void)
{
    if (!g_pm.started)
        return UINT32_MAX;

    if (!g_pm.on_channel || g_pm.reserved_21e)
        return UINT32_C(0xfff1ffff);

    return UINT32_MAX;
}
