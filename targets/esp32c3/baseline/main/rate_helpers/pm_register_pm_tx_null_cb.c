/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_pm_tx_null_func;

uint32_t pm_register_pm_tx_null_cb(uint32_t callback)
{
    g_pm_tx_null_func = (void *)(uintptr_t)callback;
    return 1;
}
