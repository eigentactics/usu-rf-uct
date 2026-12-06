/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/wifi_defs.h"
#include "pp/trc.h"

extern uint8_t g_ic[];
extern void wifi_log(int, int, int, const char *, ...);

int trc_update_ifx_phy_mode(uint8_t ifx, uint8_t mode)
{
    if (ifx > 1) {
        wifi_log(6, 512, 1, "update default trc: invalid ifx");
        return ESP_ERR_INVALID_ARG;
    }

    struct trc *trc = g_per_conn_trc[TRC_DEFAULT_STA + ifx];
    unsigned int ofdm = (g_ic[0x1d4] >> (4u + ifx)) & 1u;
    struct rc_sched *table;
    struct rc_sched *sched;

    if (mode == TRC_PHY_LR) {
        table = rcLoRaSchedTbl;
        sched = &rcLoRaSchedTbl[1];
    } else {
        table = ofdm ? &rcP2P11GSchedTbl[7] : &rc11BSchedTbl[3];
        sched = table;
    }

    trc->cur_sched = sched;
    trc->sched_table = table;
    trc->basic_sched = table;
    trc->alt_sched = sched;
    return 0;
}
