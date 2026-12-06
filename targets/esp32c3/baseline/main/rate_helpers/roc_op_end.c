/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/offchan.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern int pm_offchan_is_waiting(void);
extern void pm_offchan_execute_ready_cb(uint32_t);
extern uint8_t *chm_get_home_channel(void);
extern void chm_return_home_channel(void);
extern void chm_release_lock(void);
extern void pm_on_channel(void);
extern void pm_wake_done(void);
extern void sta_reset_beacon_timeout(void);
extern int wifi_set_rx_policy(uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_event_post(uint32_t, void *, uint32_t);

typedef void (*roc_done_fn)(uint32_t, uint8_t, bool);

/* wifi_set_rx_policy() mode used while off channel (roc_op_start). */
#define RX_POLICY_OFFCHAN 13

void roc_op_end(void *unused, uint32_t status)
{
    _Alignas(16) uint8_t time_value[16];

    (void)unused;
    if (pm_offchan_is_waiting())
        pm_offchan_execute_ready_cb(4);

    (void)chm_get_home_channel();
    (void)g_osi_funcs_p->_get_time(time_value); /* read and discarded, as in retail */

    chm_return_home_channel();
    chm_release_lock();
    if (g_offchan_ctx.on_channel == 0)
        pm_on_channel();
    pm_wake_done();
    sta_reset_beacon_timeout();

    if (g_ic.rx_policy == RX_POLICY_OFFCHAN) {
        wifi_log(1, 12, 4, "filter: set rx policy=%d",
                 (unsigned)g_offchan_ctx.saved_rx_policy);
        (void)wifi_set_rx_policy(g_offchan_ctx.saved_rx_policy);
    }

    if (g_offchan_ctx.trigger != OFFCHAN_TRIGGER_FTM) {
        uint8_t op_id = g_offchan_ctx.op_id;

        if (g_offchan_ctx.done_cb != NULL) {
            wifi_log(1, 2, 4, "ROC: Running registered roc done cb for ROC operation with ID %d",
                     (unsigned)op_id);
            ((roc_done_fn)g_offchan_ctx.done_cb)((uint32_t)(uintptr_t)g_offchan_ctx.context,
                                                 g_offchan_ctx.op_id, status != 0);
        } else {
            struct offchan_roc_done_event event = {
                .context = (uint32_t)(uintptr_t)g_offchan_ctx.context,
                .status = status != 0,
                .op_id = op_id,
                .channel = g_offchan_ctx.channel,
            };

            wifi_log(1, 2, 4, "ROC: Posting ROC done event for ROC operation with ID %d",
                     (unsigned)op_id);
            wifi_event_post(NET80211_WIFI_EVENT_ROC_DONE, &event, sizeof event);
        }
    }

    (void)memset(&g_offchan_ctx, 0, sizeof g_offchan_ctx);
}
