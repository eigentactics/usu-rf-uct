/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/beacon_offset.h"

void pm_beacon_offset_add_total_counter(void)
{
    s_pm_beacon_offset.total_count++;
}
