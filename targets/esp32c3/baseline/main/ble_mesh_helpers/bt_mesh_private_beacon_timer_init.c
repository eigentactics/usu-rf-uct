/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
struct k_delayed_work;
struct k_work;

extern struct k_delayed_work mpb_timer;
extern void prb_send_timeout(struct k_work *work);
extern int bt_mesh_timer_alloc(struct k_delayed_work *work,
                               void (*handler)(struct k_work *));

int bt_mesh_private_beacon_timer_init(void)
{
    return bt_mesh_timer_alloc(&mpb_timer, prb_send_timeout);
}
