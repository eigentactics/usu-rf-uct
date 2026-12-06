/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_timer_func;

uint32_t pp_register_timer_cb(uint32_t callback)
{
    g_timer_func = (void *)(uintptr_t)callback;
    return 1u;
}
