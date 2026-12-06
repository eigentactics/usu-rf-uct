/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
struct mesh_timer;

extern struct mesh_timer mpb_timer;
extern int bt_mesh_timer_free(struct mesh_timer *timer);

int bt_mesh_private_beacon_timer_free(void)
{
    return bt_mesh_timer_free(&mpb_timer);
}
