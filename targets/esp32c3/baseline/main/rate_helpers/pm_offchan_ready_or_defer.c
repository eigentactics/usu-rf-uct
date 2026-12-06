/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void *g_offchan_ready_cb;
extern void *g_offchan_ready_ctx;

extern void pm_off_channel(void);
extern void pm_on_channel(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

uint32_t pm_offchan_ready_or_defer(uint32_t ready_cb, uint32_t ready_ctx)
{
    if (!g_pm.on_channel)
        return 2;

    pm_off_channel();

    if (!g_pm.started)
        return 0;

    /* Wait for the sleep null to complete: pm_offchan_execute_ready_cb()
       runs the deferred operation. */
    if (g_pm.sleep_null_pending) {
        g_offchan_ready_cb = (void *)(uintptr_t)ready_cb;
        g_offchan_ready_ctx = (void *)(uintptr_t)ready_ctx;
        return 1;
    }

    if (g_pm.state != PM_STATE_WAKE)
        return 0;

    wifi_log(6u, 0x1000u, 1u, "failed to send NULL frame");
    pm_on_channel();
    return 2;
}
