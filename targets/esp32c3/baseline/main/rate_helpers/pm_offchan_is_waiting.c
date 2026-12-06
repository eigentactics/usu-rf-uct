/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_offchan_ready_cb;

uint32_t pm_offchan_is_waiting(void)
{
    return g_offchan_ready_cb != 0;
}
