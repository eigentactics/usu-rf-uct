/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/offchan.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_event_post(uint32_t, void *, uint32_t);
extern int chm_start_op(void *, uint32_t, uint32_t, void *, void *, void *);
extern void chm_release_lock(void);
extern void pm_on_channel(void);
extern void pm_wake_done(void);
extern void roc_op_start(void);
extern void roc_op_end(void *, uint32_t);

typedef void (*roc_done_fn)(uint32_t, uint8_t, uint32_t);

void roc_sess_handler(struct offchan_roc_session *session, uint32_t result)
{
    if (result > 1) {
        wifi_log(1, 2, 4, "ROC operation was cancelled");
        if (session == NULL)
            return;
    } else {
        _Alignas(4) uint8_t channel[2];
        channel[0] = session->channel;
        uint32_t wait_time_ms = session->wait_time_ms;
        channel[1] = (uint8_t)session->sec_channel;

        g_offchan_ctx.roc_in_progress = 1;

        if (chm_start_op(channel, 0, wait_time_ms, (void *)roc_op_start,
                         (void *)roc_op_end, session->rx_cb) == 0) {
            wifi_log(1, 2, 4, "ROC operation started!");
        } else {
            struct offchan_roc_done_event event = {0};

            chm_release_lock();
            event.context = (uint32_t)(uintptr_t)g_offchan_ctx.context;
            event.status = 1;
            event.op_id = g_offchan_ctx.op_id;
            event.channel = g_offchan_ctx.channel;

            if (g_offchan_ctx.done_cb != NULL) {
                wifi_log(1, 2, 4, "ROC: Running registered roc done cb for ROC operation with ID %d", (int)event.op_id);
                ((roc_done_fn)g_offchan_ctx.done_cb)(event.context, event.op_id, event.status);
                g_offchan_ctx.done_cb = NULL;
            } else {
                wifi_log(1, 2, 4, "ROC: Posting ROC done event for ROC operation with ID %d", (int)event.op_id);
                wifi_event_post(NET80211_WIFI_EVENT_ROC_DONE, &event, sizeof(event));
            }

            if (g_offchan_ctx.on_channel == 0)
                pm_on_channel();
            pm_wake_done();
            memset(&g_offchan_ctx, 0, sizeof(g_offchan_ctx));
            wifi_log(1, 2, 1, "ROC operation start failed");
        }
    }

    g_osi_funcs_p->_free(session);
}
