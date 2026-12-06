/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void pm_wake_done(void);
extern void wifi_event_post(uint32_t, void *, uint32_t);

/* The RV32 caller tests the value returned in a0. */
extern int cnx_do_handoff_result(void) __asm__("cnx_do_handoff");

void cnx_start_handoff_cb(uint32_t unused, int status)
{
    (void)unused;
    wifi_log(1, 4, 4, "handoff_cb: status=%d", status);

    if (status == 0) {
        if (cnx_do_handoff_result() == 1)
            pm_wake_done();
        return;
    }

    pm_wake_done();

    if (g_ic.mesh_enabled == 0)
        return;

    /*
     * wifi_event_sta_disconnected_t (41 bytes): the original sets only the
     * reason byte at +39.
     */
    _Alignas(4) uint8_t event[41];
    event[39] = 106;
    wifi_log(1, 4, 4, "Send disconnect event, reason=%d", 106);
    wifi_event_post(NET80211_WIFI_EVENT_STA_DISCONNECTED, event, sizeof event);
}
