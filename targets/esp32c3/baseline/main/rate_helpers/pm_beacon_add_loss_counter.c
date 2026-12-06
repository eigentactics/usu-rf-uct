/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/beacon_offset.h"
#include "pp/pm.h"

void pm_beacon_add_loss_counter(void)
{
    g_pm.beacon_loss_count++;
    if (ptr_beacon_offset_funcs->add_loss_counter != NULL)
        ptr_beacon_offset_funcs->add_loss_counter();
}
