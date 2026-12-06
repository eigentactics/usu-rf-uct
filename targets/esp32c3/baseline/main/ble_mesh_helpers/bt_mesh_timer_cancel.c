/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int bt_mesh_ext_timer_cancel(void *timer);

int bt_mesh_timer_cancel(void *timer)
{
    if (timer == 0)
        return -19;

    return bt_mesh_ext_timer_cancel(timer);
}
