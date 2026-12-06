/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int is_off_channel(void);
extern void pm_enable_send_wake_null_on_channel(void);
extern void pm_send_nullfunc(uint32_t);

void send_wake_null_timeout_process(void)
{
    if (is_off_channel())
        pm_enable_send_wake_null_on_channel();
    else
        pm_send_nullfunc(0);
}
