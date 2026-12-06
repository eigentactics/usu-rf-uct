/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mesh_timer_func;

void mesh_register_timer_cb(uint32_t callback)
{
    mesh_timer_func = (void *)(uintptr_t)callback;
}
