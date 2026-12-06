/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/beacon_offset.h"
#include "pp/pm.h"

void pm_beacon_add_total_counter(void)
{
    g_pm.beacon_total_count++;
    if (ptr_beacon_offset_funcs->add_total_counter != NULL)
        ptr_beacon_offset_funcs->add_total_counter();
}
