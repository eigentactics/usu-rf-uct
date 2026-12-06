/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include "pp/beacon_offset.h"
#include "pp/pm.h"

/* Enabling restarts beacon-offset sampling through its reset hook. */
void pm_tbtt_quick_wake_configure(bool enable)
{
    g_pm.tbtt_quick_wake = enable;
    if (enable && ptr_beacon_offset_funcs->reset != NULL)
        ptr_beacon_offset_funcs->reset();
}
