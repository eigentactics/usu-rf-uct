/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "pp/trc.h"

extern uint8_t g_mesh_is_started;

extern void wifi_log(int, int, int, const char *, ...);
extern uint8_t rcGetHighestRateIdx(struct trc *, uint8_t, uint8_t);
extern uint8_t rc11BRate2SchedIdx(uint8_t);
extern uint8_t rc11GRate2SchedIdx(uint8_t);
extern uint8_t rc11NRate2SchedIdx(uint8_t);
extern uint8_t rcLoRaRate2SchedIdx(uint8_t);
extern uint16_t rx11NRate2AMPDULimit(uint8_t);
extern void rcSetTxAmpduLimit(struct trc *, uint16_t);
extern void trcAmpduSetState(struct trc *, uint8_t);
extern void rcClearCurAMPDUSched(struct trc *);
extern void rcClearCurSched(struct trc *);

void rcUpdatePhyMode(struct trc *trc, uint8_t rssi, uint8_t p2p,
                     uint8_t rate_arg, uint8_t use_highest)
{
    uint8_t mesh_started = g_mesh_is_started;
    uint8_t lr = trc->rs_nrate;
    struct rc_sched *basic;

    if (mesh_started && p2p) {
        wifi_log(6, 512, 2, "rcUpdatePhyMode: phytype:%d, rs_nrate:%d, rssi:%d",
                 (unsigned)trc->phy_mode, (unsigned)lr, (unsigned)rssi);
    }

    uint8_t highest = rcGetHighestRateIdx(trc, rate_arg, use_highest);
    uint8_t mode = trc->phy_mode;
    unsigned rate_idx = 0; /* sched index logged by retail; 0 outside 11g/11n */
    trc->rssi = rssi;

    if (mode == TRC_PHY_LR) {
        basic = &rcLoRaSchedTbl[0];
        trc->sched_table = basic;
        trc->cur_sched = basic;
        trc->rate_to_sched_idx = rcLoRaRate2SchedIdx;
        trc->highest_rate_idx = 0;
        trc->lowest_rate_idx = 1;
        trc->sched_count = 2;
    } else if (mode == TRC_PHY_11B || mode > TRC_PHY_LR) {
        basic = &rc11BSchedTbl[3];
        trc->sched_table = rc11BSchedTbl;
        trc->cur_sched = mode == TRC_PHY_11B && use_highest
                         ? &rc11BSchedTbl[highest] : basic;
        trc->highest_rate_idx = mode == TRC_PHY_11B ? highest : 0;
        trc->lowest_rate_idx = lr ? 5 : 3;
        trc->rate_to_sched_idx = rc11BRate2SchedIdx;
        trc->sched_count = 6;
    } else {
        if (mode == TRC_PHY_11G) {
            struct rc_sched *table = p2p ? rcP2P11GSchedTbl : rc11GSchedTbl;
            unsigned index;

            trc->sched_table = table;
            trc->highest_rate_idx = highest;
            trc->lowest_rate_idx = p2p ? 7 : (lr ? 12 : 10);
            trc->rate_to_sched_idx = rc11GRate2SchedIdx;
            trc->sched_count = p2p ? 8 : 13;

            if (rssi <= 11)
                index = p2p ? 7 : 10;
            else if (rssi <= 16)
                index = 5;
            else if (rssi <= 21)
                index = 3;
            else
                index = rssi < 30 ? 2 : 0;

            if (use_highest)
                index = highest;
            trc->cur_sched = &table[index];
            rate_idx = index;
        } else {
            struct rc_sched *table;
            unsigned index;

            trc_ctl.ampdu_floor_idx = 5;
            trc_ctl.ampdu_resume_idx = 5;
            table = p2p ? rcP2P11NSchedTbl : rc11NSchedTbl;
            trc->sched_table = table;
            trc->lowest_rate_idx = p2p ? 9 : (lr ? 13 : 11);
            trc->rate_to_sched_idx = rc11NRate2SchedIdx;
            trc->sched_count = p2p ? 10 : 14;
            trc->highest_rate_idx = highest;

            if (rssi <= 11)
                index = 11;
            else if (rssi <= 16)
                index = 7;
            else if (rssi <= 21)
                index = 5;
            else if (rssi <= 26)
                index = 4;
            else if (rssi <= 29)
                index = 3;
            else if (rssi <= 33)
                index = 2;
            else
                index = highest;

            if (index < highest)
                index = highest;
            if (p2p && index > 7)
                index = 7;
            if (use_highest)
                index = highest;

            trc->cur_sched = &table[index];
            rate_idx = index;
            uint8_t ampdu_rate = table[index > 5 ? 5 : index].tries[0].rate;
            trc->ampdu_rate = ampdu_rate;
            rcSetTxAmpduLimit(trc, rx11NRate2AMPDULimit(ampdu_rate));
            trcAmpduSetState(trc, TRC_TX_AMPDU_RESUMING);
            trc->tx_ampdu_state = TRC_TX_AMPDU_RESUMING;
            rcClearCurAMPDUSched(trc);
        }

        basic = p2p ? &rcP2P11GSchedTbl[7] : BasicOFDMSched;
    }

    trc->basic_sched = basic;
    if (g_mesh_is_started && p2p)
        wifi_log(6, 512, 2, "rcUpdatePhyMode: lowestRateIdx:%d, rateIdx:%d",
                 (unsigned)trc->lowest_rate_idx, rate_idx);

    rcClearCurSched(trc);
    /* No SNR samples yet: ack_snr, ack_snr_avg, rx_snr, rx_snr_avg = 127. */
    memset(trc, 0x7f, 4);
    trc->alt_sched = lr ? &rcLoRaSchedTbl[1] : trc->basic_sched;
}
