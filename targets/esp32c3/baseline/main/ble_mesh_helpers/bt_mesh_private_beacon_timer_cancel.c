/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uintptr_t mpb_timer;
extern uintptr_t bt_mesh_timer_cancel(uintptr_t timer);

uintptr_t bt_mesh_private_beacon_timer_cancel(void)
{
    return bt_mesh_timer_cancel(mpb_timer);
}
