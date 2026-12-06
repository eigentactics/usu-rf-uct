/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pm.h"

void pm_beacon_loss_info_clean(void)
{
    g_pm.beacon_loss_count = 0;
    g_pm.beacon_total_count = 0;
}
