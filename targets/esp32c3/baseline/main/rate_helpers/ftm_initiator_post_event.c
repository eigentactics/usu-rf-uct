/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ftm.h"
#include "net80211/wifi_defs.h"

extern int wifi_event_post(uint32_t, void *, uint32_t);

/* Post WIFI_EVENT_FTM_REPORT for the current initiator session. */
void ftm_initiator_post_event(uint32_t status)
{
    struct ftm_report_event event;

    memset(&event, 0, sizeof event);
    struct ftm_initiator_session *session = s_ftm_initiator;
    memcpy(event.peer_mac, session->peer, sizeof event.peer_mac);
    event.status = status;

    if (status == FTM_STATUS_SUCCESS) {
        uint8_t count = session->report_count;
        if (count != 0) {
            uint32_t rtt_raw = session->rtt_raw;
            event.ftm_report_num_entries = count;
            event.rtt_raw = rtt_raw;

            /* ftm_get_estimated_dist(): one-way distance in cm = RTT(ns) * 15 */
            uint32_t dist = rtt_raw * UINT32_C(15);
            session->report_count = 0;
            event.dist_est = dist;
            event.rtt_est = dist / UINT32_C(15);
        }
    }

    (void)wifi_event_post(NET80211_WIFI_EVENT_FTM_REPORT, &event, sizeof event);
}
