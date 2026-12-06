/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/offchan.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void chm_cancel_op(void);
extern int wifi_set_rx_policy(uint32_t);
extern int ieee80211_sta_is_connected(void);
extern uint8_t *chm_get_current_channel(void);
extern int ftm_initiator_offchan_negotiate_sess(void);

/* wifi_set_rx_policy() mode used while off channel. */
#define RX_POLICY_OFFCHAN 13

void roc_op_start(void)
{
    struct net80211_vap *sta = net80211_sta_vap();
    _Alignas(16) unsigned char time_storage[16];

    if (sta != NULL && sta->probe_recovery != 0) {
        wifi_log(1, 2, 2, "ROC: probe recovery in progress, cancelling operation");
        chm_cancel_op();
        return;
    }

    wifi_log(1, 12, 4, "filter: set rx policy=%d", RX_POLICY_OFFCHAN);
    (void)wifi_set_rx_policy(RX_POLICY_OFFCHAN);

    if (sta != NULL && sta->bss != NULL && ieee80211_sta_is_connected() != 0)
        g_osi_funcs_p->_timer_disarm(sta->beacon_timer);

    (void)chm_get_current_channel();
    (void)g_osi_funcs_p->_get_time(time_storage); /* read and discarded, as in retail */

    if (g_offchan_ctx.trigger == OFFCHAN_TRIGGER_FTM) {
        int status = ftm_initiator_offchan_negotiate_sess();
        if (status != 0) {
            wifi_log(1, 2, 1, "ROC: FTM negotiation failed with error 0x%x, canceling operation", status);
            chm_cancel_op();
        }
    }
}
