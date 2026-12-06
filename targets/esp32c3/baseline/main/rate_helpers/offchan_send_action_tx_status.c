/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/offchan.h"
#include "net80211/wifi_defs.h"

extern void wifi_event_post(uint32_t, void *, uint32_t);

void offchan_send_action_tx_status(uint32_t ifx, uint32_t status)
{
    if (g_offchan_ctx.tx_in_progress == 0)
        return;

    /* The retail code leaves the two trailing pad bytes unwritten. */
    struct offchan_tx_status_event event;

    event.context = (uint32_t)(uintptr_t)g_offchan_ctx.context;
    event.op_id = g_offchan_ctx.op_id;
    event.channel = g_offchan_ctx.channel;
    event.ifx = (ifx != 0);
    event.status = status;

    wifi_event_post(NET80211_WIFI_EVENT_ACTION_TX_STATUS, &event, sizeof event);
}
