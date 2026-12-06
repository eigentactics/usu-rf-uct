/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_config_func;

uint32_t pp_register_config_cb(uint32_t config_cb)
{
    g_config_func = (void *)(uintptr_t)config_cb;
    return 1u;
}
