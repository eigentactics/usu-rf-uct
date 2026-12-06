/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_offchan_ready_cb;
extern void *g_offchan_ready_ctx;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

uint32_t pm_offchan_execute_ready_cb(uint32_t value)
{
    typedef uint32_t (*ready_cb_t)(void *, uint8_t);

    if (g_offchan_ready_cb == 0)
        return value;

    wifi_log(6u, 0x1000u, 4u, "Executing offchan operation %p", g_offchan_ready_cb);

    ready_cb_t callback = (ready_cb_t)g_offchan_ready_cb;
    g_offchan_ready_cb = 0;

    void *context = g_offchan_ready_ctx;
    g_offchan_ready_ctx = 0;

    return callback(context, (uint8_t)value);
}
