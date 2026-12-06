/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/pm.h"

void pm_beacon_loss_info_get(uint32_t *total, uint32_t *loss)
{
    *total = g_pm.beacon_total_count;
    *loss = g_pm.beacon_loss_count;
}
