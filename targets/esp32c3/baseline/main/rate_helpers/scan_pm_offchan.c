/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ic.h"

extern int pm_offchan_ready_or_defer(void (*callback)(uint32_t, uint32_t),
                                    uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/*
 * Run callback once power management allows leaving the home channel:
 * at once under mesh or when PM is ready, later when PM defers it.
 */
int scan_pm_offchan(void (*callback)(uint32_t, uint32_t))
{
    if (g_ic.mesh_enabled != 0) {
        callback(0, 0);
        return 0;
    }

    int result = pm_offchan_ready_or_defer(callback, 0);
    if (result == 0) {
        callback(0, 0);
    } else if (result == 2) {
        wifi_log(1, 8, 2, "scan: failed to change power status");
        return -1;
    }

    return 0;
}
