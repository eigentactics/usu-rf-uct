/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libpp.a(trc.o) rate-control state.
 *
 * trc_ctl (nm -S 0x1c) is defined in trc_data.c as a byte array of that size
 * and alignment; struct trc_ctl names it for the files that include this
 * header. Each connection has a 136-byte struct trc that rc_enable_trc() and
 * trc_init() allocate with _wifi_zalloc; g_per_conn_trc[] holds one per
 * connection index plus the two per-interface defaults. The retry schedule
 * tables (rc11BSchedTbl and the others, trc_data.c byte arrays) are arrays
 * of 12-byte struct rc_sched. Only fields with evidence are named (noted
 * inline); unknown ranges stay reserved_<offset>.
 */
#ifndef PP_TRC_H
#define PP_TRC_H

#include <stddef.h>
#include <stdint.h>

/* g_per_conn_trc[] slots: connection indexes below TRC_DEFAULT_STA, then the
   defaults rc_get_trc_default() returns for WIFI_IF_STA and WIFI_IF_AP. */
#define TRC_DEFAULT_STA 17
#define TRC_DEFAULT_AP 18
#define TRC_SLOTS 19

/* trc.tx_ampdu_state and trc.tid_ampdu_state[] values: trc_onAmpduOp() sets
   IDLE when a TID's session ends and OPERATIONAL when it starts (the value
   trc_isTxAmpduOperational() tests); trcStopAmpdu() sets STOPPED and
   trcResumeAmpdu() and rcUpdatePhyMode() RESUMING. */
#define TRC_TX_AMPDU_IDLE 1
#define TRC_TX_AMPDU_OPERATIONAL 2
#define TRC_TX_AMPDU_STOPPED 3
#define TRC_TX_AMPDU_RESUMING 4

/* trc_onAmpduOp() operations. */
#define TRC_AMPDU_OP_DEL 1
#define TRC_AMPDU_OP_ADD 2
#define TRC_AMPDU_OP_STOP 3

/* trc.ampdu_flags bits. trc_onScanStart() sets both HOLD bits and
   trc_onScanDone() clears them. */
#define TRC_HOLD_RX_SNR 0x01u    /* rcUpdateRxDone() skips its sample */
#define TRC_HOLD_ACK_SNR 0x04u   /* rcUpdateTxDone*() skip rcUpdateAckSnr() */
#define TRC_AMPDU_ON 0x80u       /* trc_isAmpduOn(); set by TRC_AMPDU_OP_ADD */

/* trc.rc_flags bits. */
#define TRC_RC_FIX_RATE 0x01u        /* rcGetSched(): use fix_rate[0] */
#define TRC_RC_FIX_RATE_OTHER 0x02u  /* rcGetSched(): use fix_rate[1] */
#define TRC_RC_FIX_AMPDU_RATE 0x04u  /* rcGetAmpduSched(): use fix_ampdu_rate */
#define TRC_RC_DEFAULT_OFDM 0x40u    /* trc_update_def_rate() with OFDM */
#define TRC_RC_DEFAULT 0x80u         /* default trc: no rate adaptation */

/* trc.phy_mode ("phytype:%d", rcUpdatePhyMode()): 2-5 are the HT modes
   (rcUpdatePhyMode() uses the 11n tables for them); rcUpdateAMPDUParam()
   doubles the MPDU spacing from 4 up, the HT40 modes. */
#define TRC_PHY_11B 0
#define TRC_PHY_11G 1
#define TRC_PHY_HT20 2
#define TRC_PHY_HT40 4
#define TRC_PHY_LR 6

/* trc.rssi value trc_onAmpduOp() stores after an ADD. */
#define TRC_AMPDU_RSSI_RESET 33

/* rcClearCurSched() and rcClearCurAMPDUSched() reset trc.probe_interval to
   this many microseconds; failed probes double it. */
#define TRC_PROBE_INTERVAL_US 500000u

/* One (rate, attempts) step of a retry schedule: rcGetRate() walks them. */
struct rc_sched_try {
    uint8_t rate;
    uint8_t count;
};

struct rc_sched {
    struct rc_sched_try tries[4];
    /* Total attempts (the sum of the counts): rcReachRetryLimit(). */
    uint8_t retry_limit;
    /* TRC_PER_IS_GOOD() and rcUpdateRate() thresholds. */
    uint8_t per_threshold;
    /* Position in its table, written by rcBuildIndex(). */
    uint8_t index;
    /* RC_SCHED_PROBING: set by rcUpSched(), cleared by rcUpdateRate() once
       the higher rate holds. */
    uint8_t flags;
};

#define RC_SCHED_PROBING 0x01u

/* trc.rate_to_sched_idx: rc11BRate2SchedIdx() and its siblings. */
typedef uint8_t (*trc_rate_to_sched_idx_fn)(uint8_t rate);

struct trc_ctl {
    /* rcUpdateRate() counts its evaluations; it only lowers a non-probing
       rate on every fourth one. */
    uint32_t update_count;
    /* Connection-index bits per wifi_interface_t: set by rc_enable_trc(),
       cleared by rc_disable_trc(), searched by rc_get_trc(). These index the
       array with any u8 interface; rcAttach() clears only WIFI_IF_STA and
       WIFI_IF_AP, the two with default trcs. */
    uint32_t ifx_mask[4];
    /* Every enabled connection index (rc_get_mask()). */
    uint32_t active_mask;
    /* AMPDU rate-index limits, both set to 5 by rcUpdatePhyMode(): at
       ampdu_floor_idx rcAmpduLowerRate() stops aggregation and trcStopAmpdu()
       falls back to schedule ampdu_floor_idx - 1; trc_onPPTxDone() resumes
       it once the schedule index is below ampdu_resume_idx - 1. */
    uint8_t ampdu_floor_idx;
    uint8_t ampdu_resume_idx;
    uint8_t reserved_1a[0x1c - 0x1a];
};

struct trc {
    /* rcUpdateAckSnr(): the last ACK SNR and its running average (127: no
       sample yet; rcUpdatePhyMode() resets all four bytes to 127). The
       average is the rssi argument of rssi_margin(). */
    int8_t ack_snr;
    int8_t ack_snr_avg;
    /* rcUpdateRxDone(): the same pair for received frames. */
    int8_t rx_snr;
    int8_t rx_snr_avg;
    /* Schedule index bounds: rcUpSched() stops at highest_rate_idx (the
       rcGetHighestRateIdx() result), rcLowerSched() at lowest_rate_idx
       ("lowestRateIdx:%d", rcUpdatePhyMode()). */
    uint8_t highest_rate_idx;
    uint8_t lowest_rate_idx;
    /* Entries in sched_table (rcUpdatePhyMode(): 6 for rc11BSchedTbl, 13 for
       rc11GSchedTbl, ...). */
    uint8_t sched_count;
    /* rcTxUpdatePer(): grows with heavy retries, cleared by light ones;
       above 6 it lowers the schedule. */
    uint8_t retry_penalty;
    /* rc_set_per_conn_fix_rate(): the fixed rate for TX descriptors with and
       without word 0 bit 3 (rcGetSched(), rcGetRate()). */
    uint8_t fix_rate[2];
    /* rc_set_per_conn_fix_rate(): fixed MCS for aggregates (rcGetAmpduSched()). */
    uint8_t fix_ampdu_rate;
    /* TRC_RC_* bits. */
    uint8_t rc_flags;
    /* rcUpdateTxDoneAmpdu2(): consecutive aggregates without a failed
       subframe, and the subframes they carried; rcGetAmpduSched() adds the
       streak to the rate index. */
    uint8_t ampdu_streak;
    /* Current aggregate rate (rcAmpduLowerRate(), trcResumeAmpdu()). */
    uint8_t ampdu_rate;
    /* trc_SetTxAmpduState(); TRC_TX_AMPDU_* values. */
    uint8_t tx_ampdu_state;
    uint8_t ampdu_streak_frames;
    /* TIDs with an aggregation session (trc_onAmpduOp()), and each TID's
       TRC_TX_AMPDU_* state (trcAmpduSetState(), trc_tid_isTxAmpduOperational()). */
    uint8_t ampdu_tid_mask;
    uint8_t tid_ampdu_state[8];
    /* TRC_HOLD_* and TRC_AMPDU_ON bits. */
    uint8_t ampdu_flags;
    /* "rssi:%d" (rcUpdatePhyMode()). */
    uint8_t rssi;
    /* rcUpdateRate(): the last per_packets / per_attempts ratio (x128) and
       its average, which TRC_PER_IS_GOOD() judges. */
    uint8_t per;
    uint8_t per_avg;
    /* rcUpdateTxDoneAmpdu2(): ampdu_failed / ampdu_total (x128) and its
       average. */
    uint8_t ampdu_per;
    uint8_t ampdu_per_avg;
    /* Peer MAC address: copied by rc_enable_trc(), matched by rc_get_trc()
       and rc_disable_trc(). */
    uint8_t addr[6];
    /* The flags argument of rc_enable_trc(). */
    uint8_t enable_flags;
    /* TIDs that reached TRC_TX_AMPDU_OPERATIONAL (trc_onAmpduOp());
       cleared by rc_enable_trc() and trc_init(). */
    uint8_t ampdu_tid_started;
    /* rcUpdateTxDoneAmpdu2(): set while a higher aggregate rate is tried. */
    uint8_t ampdu_probing;
    /* Packet error statistics (rcTxUpdatePer()): the sum of transmission
       attempts and the number of packets, halved together on overflow and
       cleared by rcClearCurStat(). */
    uint32_t per_attempts;
    uint32_t per_packets;
    /* MAC clock (WIFI_MAC_CLOCK_REG) when rcLowerSched() and rcUpSched()
       last moved the schedule, and when rcUpdateRate() last evaluated. */
    uint32_t lower_sched_time;
    uint32_t up_sched_time;
    uint32_t update_time;
    /* rcUpdateTxDone(): completions on cur_sched since the last evaluation. */
    uint32_t tx_done_count;
    /* rcUpdateTxDoneAmpdu2(): subframes sent and failed, halved together on
       overflow. */
    uint32_t ampdu_total;
    uint32_t ampdu_failed;
    /* Only ever cleared (rcClearCurAMPDUSched(), rcUpdateTxDoneAmpdu2()). */
    uint32_t reserved_48;
    /* MAC clock at the last aggregate evaluation, rcAmpduLowerRate() and
       aggregate probe (rcUpdateTxDoneAmpdu2()). */
    uint32_t ampdu_update_time;
    uint32_t ampdu_lower_time;
    uint32_t ampdu_probe_time;
    uint32_t ampdu_update_count;
    /* Microseconds before a higher rate is tried again
       (TRC_PROBE_INTERVAL_US, doubled by failed probes). */
    uint32_t probe_interval;
    /* Schedules: the adaptive one, the one for TX descriptors without word 0
       bit 3, and the one for word 0 bit 1 (rcGetSched()). */
    struct rc_sched *cur_sched;
    struct rc_sched *basic_sched;
    struct rc_sched *alt_sched;
    /* trc_init() points it at rcP2P11GSchedTbl[7], the default OFDM schedule. */
    struct rc_sched *default_ofdm_sched;
    /* The table cur_sched moves in, and its rate-to-index function. */
    struct rc_sched *sched_table;
    trc_rate_to_sched_idx_fn rate_to_sched_idx;
    /* rcUpdateAMPDUParam(): maximum A-MPDU length (from the peer's
       exponent) and the MPDU spacing from its density; rcSetTxAmpduLimit()
       derives ampdu_limit and ampdu_limit_half from it. */
    uint16_t ampdu_max_len;
    uint16_t ampdu_limit_half;
    uint16_t ampdu_limit;
    uint16_t ampdu_spacing;
    /* g_per_conn_trc[] slot (rc_enable_trc()). */
    uint8_t index;
    /* wifi_interface_t: rc_enable_trc()'s ifx; trc_init() sets the two
       defaults' to WIFI_IF_STA and WIFI_IF_AP. */
    uint8_t ifx;
    /* TRC_PHY_*. */
    uint8_t phy_mode;
    /* rcUpdateRate(): set when the schedule sits at its lowest 11b or LR
       rate, cleared when it moves up from 11b rate 0. ppProcessTxQ()
       fragments non-A-MPDU frames to a peer whose rate_floor is 1. */
    uint8_t rate_floor;
    uint8_t reserved_84[0x87 - 0x84];
    /* "rs_nrate:%d" (rcUpdatePhyMode()): selects the LR schedules. */
    uint8_t rs_nrate;
};

_Static_assert(sizeof(struct rc_sched) == 12, "schedule entry stride");
_Static_assert(offsetof(struct rc_sched, retry_limit) == 8, "retry_limit");
_Static_assert(offsetof(struct rc_sched, per_threshold) == 9, "per_threshold");
_Static_assert(offsetof(struct rc_sched, index) == 10, "index");
_Static_assert(offsetof(struct rc_sched, flags) == 11, "flags");

_Static_assert(sizeof(struct trc_ctl) == 0x1c, "trc_ctl size");
_Static_assert(_Alignof(struct trc_ctl) == 4, "trc_ctl alignment");
_Static_assert(offsetof(struct trc_ctl, update_count) == 0x0, "update_count");
_Static_assert(offsetof(struct trc_ctl, ifx_mask) == 0x4, "ifx_mask");
_Static_assert(offsetof(struct trc_ctl, active_mask) == 0x14, "active_mask");
_Static_assert(offsetof(struct trc_ctl, ampdu_floor_idx) == 0x18, "ampdu_floor_idx");
_Static_assert(offsetof(struct trc_ctl, ampdu_resume_idx) == 0x19, "ampdu_resume_idx");

_Static_assert(sizeof(struct trc) == 136, "per-connection trc size");
_Static_assert(offsetof(struct trc, ack_snr_avg) == 1, "ack_snr_avg");
_Static_assert(offsetof(struct trc, rx_snr) == 2, "rx_snr");
_Static_assert(offsetof(struct trc, rx_snr_avg) == 3, "rx_snr_avg");
_Static_assert(offsetof(struct trc, highest_rate_idx) == 4, "highest_rate_idx");
_Static_assert(offsetof(struct trc, lowest_rate_idx) == 5, "lowest_rate_idx");
_Static_assert(offsetof(struct trc, sched_count) == 6, "sched_count");
_Static_assert(offsetof(struct trc, retry_penalty) == 7, "retry_penalty");
_Static_assert(offsetof(struct trc, fix_rate) == 8, "fix_rate");
_Static_assert(offsetof(struct trc, fix_ampdu_rate) == 10, "fix_ampdu_rate");
_Static_assert(offsetof(struct trc, rc_flags) == 11, "rc_flags");
_Static_assert(offsetof(struct trc, ampdu_streak) == 12, "ampdu_streak");
_Static_assert(offsetof(struct trc, ampdu_rate) == 13, "ampdu_rate");
_Static_assert(offsetof(struct trc, tx_ampdu_state) == 0xe, "tx_ampdu_state");
_Static_assert(offsetof(struct trc, ampdu_streak_frames) == 15, "ampdu_streak_frames");
_Static_assert(offsetof(struct trc, ampdu_tid_mask) == 16, "ampdu_tid_mask");
_Static_assert(offsetof(struct trc, tid_ampdu_state) == 17, "tid_ampdu_state");
_Static_assert(offsetof(struct trc, ampdu_flags) == 0x19, "ampdu_flags");
_Static_assert(offsetof(struct trc, rssi) == 26, "rssi");
_Static_assert(offsetof(struct trc, per) == 27, "per");
_Static_assert(offsetof(struct trc, per_avg) == 28, "per_avg");
_Static_assert(offsetof(struct trc, ampdu_per) == 29, "ampdu_per");
_Static_assert(offsetof(struct trc, ampdu_per_avg) == 30, "ampdu_per_avg");
_Static_assert(offsetof(struct trc, addr) == 0x1f, "addr");
_Static_assert(offsetof(struct trc, enable_flags) == 0x25, "enable_flags");
_Static_assert(offsetof(struct trc, ampdu_tid_started) == 38, "ampdu_tid_started");
_Static_assert(offsetof(struct trc, ampdu_probing) == 39, "ampdu_probing");
_Static_assert(offsetof(struct trc, per_attempts) == 0x28, "per_attempts");
_Static_assert(offsetof(struct trc, per_packets) == 0x2c, "per_packets");
_Static_assert(offsetof(struct trc, lower_sched_time) == 48, "lower_sched_time");
_Static_assert(offsetof(struct trc, up_sched_time) == 52, "up_sched_time");
_Static_assert(offsetof(struct trc, update_time) == 56, "update_time");
_Static_assert(offsetof(struct trc, tx_done_count) == 60, "tx_done_count");
_Static_assert(offsetof(struct trc, ampdu_total) == 64, "ampdu_total");
_Static_assert(offsetof(struct trc, ampdu_failed) == 68, "ampdu_failed");
_Static_assert(offsetof(struct trc, reserved_48) == 0x48, "reserved_48");
_Static_assert(offsetof(struct trc, ampdu_update_time) == 76, "ampdu_update_time");
_Static_assert(offsetof(struct trc, ampdu_lower_time) == 80, "ampdu_lower_time");
_Static_assert(offsetof(struct trc, ampdu_probe_time) == 84, "ampdu_probe_time");
_Static_assert(offsetof(struct trc, ampdu_update_count) == 88, "ampdu_update_count");
_Static_assert(offsetof(struct trc, probe_interval) == 92, "probe_interval");
_Static_assert(offsetof(struct trc, cur_sched) == 96, "cur_sched");
_Static_assert(offsetof(struct trc, basic_sched) == 100, "basic_sched");
_Static_assert(offsetof(struct trc, alt_sched) == 104, "alt_sched");
_Static_assert(offsetof(struct trc, default_ofdm_sched) == 108, "default_ofdm_sched");
_Static_assert(offsetof(struct trc, sched_table) == 112, "sched_table");
_Static_assert(offsetof(struct trc, rate_to_sched_idx) == 116, "rate_to_sched_idx");
_Static_assert(offsetof(struct trc, ampdu_max_len) == 120, "ampdu_max_len");
_Static_assert(offsetof(struct trc, ampdu_limit_half) == 122, "ampdu_limit_half");
_Static_assert(offsetof(struct trc, ampdu_limit) == 124, "ampdu_limit");
_Static_assert(offsetof(struct trc, ampdu_spacing) == 126, "ampdu_spacing");
_Static_assert(offsetof(struct trc, index) == 0x80, "index");
_Static_assert(offsetof(struct trc, ifx) == 0x81, "ifx");
_Static_assert(offsetof(struct trc, phy_mode) == 130, "phy_mode");
_Static_assert(offsetof(struct trc, rate_floor) == 131, "rate_floor");
_Static_assert(offsetof(struct trc, rs_nrate) == 135, "rs_nrate");

extern struct trc_ctl trc_ctl;
extern struct trc *g_per_conn_trc[TRC_SLOTS];

/* Retry schedule tables (trc_data.c; sizes are the retail nm -S / 12). */
extern struct rc_sched BAROFDMSched[1];
extern struct rc_sched BasicOFDMSched[1];
extern struct rc_sched rcLoRaSchedTbl[2];
extern struct rc_sched rc11BSchedTbl[6];
extern struct rc_sched rcP2P11GSchedTbl[8];
extern struct rc_sched rc11GSchedTbl[13];
extern struct rc_sched rcP2P11NSchedTbl[10];
extern struct rc_sched rc11NSchedTbl[14];

#endif
