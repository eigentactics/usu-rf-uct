/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ic.h"
#include "net80211/scan.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_set_rx_policy(uint32_t);
extern uint32_t chm_get_channel_index(uint8_t);
extern void clear_bss_queue(void);
extern void scan_inter_channel_timeout_process(uint32_t);

void scan_start_handler(uint32_t arg0, uint32_t status)
{
    (void)arg0;

    if (status == 4u) {
        wifi_log(1u, 8u, 4u, "scan is cancelled");
        return;
    }

    if ((g_scan->ss_state & NET80211_SCAN_SS_RUNNING) == 0u) {
        wifi_log(1u, 8u, 4u, "scan is already cancelled");
        return;
    }

    wifi_log(1u, 12u, 4u, "filter: set rx policy=%d", 3u);
    wifi_set_rx_policy(3u);

    struct net80211_scan *scan = g_scan;
    uint32_t type = scan->type;
    if ((type & 0x1000u) == 0u) {
        if ((type & (NET80211_SCAN_T_CHAN_BITMAP | 0x100u)) != 0u)
            scan->chan_index = 0;
        else
            scan->chan_index = (uint8_t)chm_get_channel_index(scan->des_chan);
    }

    clear_bss_queue();

    scan = g_scan;
    uint32_t timer = *(volatile uint32_t *)(uintptr_t)0x60035000u;
    wifi_log(1u, 8u, 4u,
             "start scan: type=0x%x, priority=%d, cb=%p, arg=%p, ss_state=0x%x, time=%d, index=%d",
             (unsigned)scan->type, (unsigned)scan->priority, scan->done_cb, scan->done_arg,
             (unsigned)scan->ss_state, (unsigned)timer, (unsigned)scan->chan_index);

    const uint32_t *cnx_state = (const uint32_t *)(const void *)g_ic.cnx_mgr;
    if ((*cnx_state & 2u) != 0u) {
        scan_inter_channel_timeout_process(0u);
        return;
    }

    wifi_log(1u, 8u, 2u, "scan not start, cnx_state=%d", (int)*cnx_state);
}
