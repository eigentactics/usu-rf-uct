/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mpb_timer;
extern void bt_mesh_timer_cancel(void *timer);
extern uintptr_t bt_mesh_timer_submit(void *timer, uint32_t delay);

uintptr_t bt_mesh_private_beacon_timer_reset(void)
{
    bt_mesh_timer_cancel(mpb_timer);
    return bt_mesh_timer_submit(mpb_timer, UINT32_C(10000));
}
