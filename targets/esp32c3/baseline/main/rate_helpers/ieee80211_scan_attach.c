/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/scan.h"

extern uint8_t g_scan_chan_list[];

extern void scan_reset_default_app_params(void);
extern void scan_inter_channel_timeout(void *);
extern void scan_enter_oper_channel(void *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void ieee80211_scan_attach(struct ieee80211com *ic)
{
    struct net80211_scan *scan = g_scan;

    ic->scan = scan;
    scan->des_chan = UINT8_MAX;
    scan->active_max = 120;
    scan->passive = 360;
    scan->chan_list = g_scan_chan_list;
    scan->nchans = 14;
    /* One halfword store that also clears coex_background_scan. */
    *(uint16_t *)&scan->home_chan_dwell_time = 30;
    scan->active_min = 0;
    scan->show_hidden = 0;
    scan->history_num = 0;
    scan->scan_id = 0;
    scan->max_scan_ap_num = 0;

    scan_reset_default_app_params();

    g_osi_funcs_p->_timer_setfn(g_scan->inter_chan_timer, (void *)scan_inter_channel_timeout, NULL);
    g_osi_funcs_p->_timer_setfn(g_scan->oper_chan_timer, (void *)scan_enter_oper_channel, NULL);

    scan = g_scan;
    ic->pending_tx_tail = &ic->pending_tx_head;
    ic->pending_tx_head = NULL;

    wifi_log(1, 9, 5, "hint=%d, act_dur=<%d,%d>, pas_dur=%d, nchans=%d history_num=%d",
             (unsigned)scan->des_chan, (unsigned)scan->active_min,
             (unsigned)scan->active_max, (unsigned)scan->passive,
             (unsigned)scan->nchans, (unsigned)scan->history_num);
}
