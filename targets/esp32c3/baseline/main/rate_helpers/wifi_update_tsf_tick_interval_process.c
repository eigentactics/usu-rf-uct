/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void ic_update_tsf_tick_interval(void *);

int wifi_update_tsf_tick_interval_process(void *arg)
{
    ic_update_tsf_tick_interval(arg);
    return 0;
}
