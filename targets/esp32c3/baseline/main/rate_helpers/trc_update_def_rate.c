/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

extern void wifi_log(int, int, int, const char *, ...);

void trc_update_def_rate(uint8_t unused, uint8_t ifx, uint8_t use_ofdm)
{
    (void)unused;

    if (ifx > 1) {
        wifi_log(6, 512, 2, "invalid interface!");
        return;
    }

    struct trc *trc = g_per_conn_trc[TRC_DEFAULT_STA + ifx];
    struct rc_sched *table = use_ofdm ? rcP2P11GSchedTbl : rc11BSchedTbl;
    /* rcP2P11GSchedTbl[7] (6 Mbit/s) or rc11BSchedTbl[3] (1 Mbit/s). */
    struct rc_sched *sched = &table[use_ofdm ? 7 : 3];
    uint8_t rc_flags = use_ofdm ? TRC_RC_DEFAULT_OFDM : TRC_RC_DEFAULT;
    volatile struct trc *v = trc;

    v->sched_table = table;

    if (ifx == 0 && use_ofdm)
        v->rc_flags = rc_flags;

    v->cur_sched = sched;
    v->basic_sched = sched;
    v->alt_sched = sched;

    if (ifx != 0 || !use_ofdm)
        v->rc_flags = rc_flags;

    v->phy_mode = use_ofdm != 0;
}
