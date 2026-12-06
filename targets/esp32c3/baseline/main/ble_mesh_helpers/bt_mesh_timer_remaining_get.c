/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t bt_mesh_ext_timer_remaining_get(void *timer);

uint32_t bt_mesh_timer_remaining_get(void *timer)
{
    if (timer == 0) {
        return 0;
    }

    return bt_mesh_ext_timer_remaining_get(timer);
}
