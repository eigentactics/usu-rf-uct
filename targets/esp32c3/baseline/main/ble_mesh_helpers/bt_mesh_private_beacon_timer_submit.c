/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *mpb_timer;
extern int bt_mesh_timer_submit(void *timer, uint32_t delay);

int bt_mesh_private_beacon_timer_submit(uint32_t delay)
{
    return bt_mesh_timer_submit(mpb_timer, delay);
}
