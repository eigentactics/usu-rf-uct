/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int bt_mesh_ext_timer_submit(void *timer, uint32_t timeout);

int bt_mesh_timer_submit(void *timer, uint32_t timeout)
{
    if (!timer)
        return -19;

    return bt_mesh_ext_timer_submit(timer, timeout);
}
