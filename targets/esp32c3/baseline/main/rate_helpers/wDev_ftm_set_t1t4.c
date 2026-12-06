/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void (*g_wdev_set_t1t4_cb)(void *);

void wDev_ftm_set_t1t4(void *arg)
{
    void (*cb)(void *) = g_wdev_set_t1t4_cb;

    if (cb)
        cb(arg);
}
