/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **bt_rf_coex_hooks_p;

uint32_t bt_rf_coex_hooks_p_set(uint32_t hooks)
{
    bt_rf_coex_hooks_p = (void **)(uintptr_t)hooks;
    return hooks;
}
