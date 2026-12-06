/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"
#include "pp/trc.h"

extern void wifi_log(int, int, int, const char *, ...);

static void init_default_trc(struct trc *trc, uint8_t ifx)
{
    trc->cur_sched = &rc11BSchedTbl[3];
    trc->sched_table = rc11BSchedTbl;
    trc->basic_sched = &rc11BSchedTbl[3];
    trc->alt_sched = &rc11BSchedTbl[3];
    trc->default_ofdm_sched = &rcP2P11GSchedTbl[7];
    trc->rc_flags = TRC_RC_DEFAULT;
    trc->ampdu_tid_started = 0;
    trc->rate_floor = 0;
    trc->ifx = ifx;
}

int trc_init(void)
{
    g_per_conn_trc[TRC_DEFAULT_STA] = g_osi_funcs_p->_wifi_zalloc(sizeof(struct trc));
    struct trc *ap = g_osi_funcs_p->_wifi_zalloc(sizeof(struct trc));
    struct trc *sta = g_per_conn_trc[TRC_DEFAULT_STA];
    g_per_conn_trc[TRC_DEFAULT_AP] = ap;

    if (sta == NULL || ap == NULL) {
        wifi_log(6, 512, 1, "trc init fail, no mem");
        return ESP_ERR_NO_MEM;
    }

    init_default_trc(sta, 0);
    init_default_trc(ap, 1);
    return 0;
}
