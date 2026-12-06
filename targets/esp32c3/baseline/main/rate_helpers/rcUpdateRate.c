/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/mac_regs.h"
#include "pp/trc.h"

extern void rcClearCurSched(struct trc *);
extern int TRC_PER_IS_GOOD(struct trc *, uint32_t);
extern int rssi_margin(uint8_t, uint8_t);
extern void rcLowerSched(struct trc *, uint8_t);
extern void rcUpSched(struct trc *);

/* This call site passes and compares the full RV32 argument and return
   registers. Using the narrow prototype here would change those operations. */
extern uint32_t trc_calc_duration_rv32(uint32_t, uint32_t)
    __asm__("trc_calc_duration");

void rcUpdateRate(struct trc *trc)
{
    volatile struct trc *p = trc;
    uint32_t attempts = p->per_attempts;
    uint32_t now = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    uint32_t last = p->update_time;
    volatile struct rc_sched *sched;

    if (attempts == 0 || p->tx_done_count <= 99u ||
        trc_calc_duration_rv32(now, last) <= 124999u) {
        if (p->tx_ampdu_state != TRC_TX_AMPDU_OPERATIONAL)
            return;

        /* Aggregating: follow the aggregate rate's schedule instead. */
        uint32_t stamp = p->ampdu_update_time;
        if (trc_calc_duration_rv32(stamp, last) <= 124999u)
            return;

        sched = p->cur_sched;
        uint8_t old_index = sched->index;
        p->update_time = stamp;
        p->probe_interval = TRC_PROBE_INTERVAL_US;
        rcClearCurSched(trc);

        trc_rate_to_sched_idx_fn index_fn = p->rate_to_sched_idx;
        uint8_t rate = p->ampdu_rate;
        struct rc_sched *table = p->sched_table;
        struct rc_sched *next = &table[index_fn(rate)];
        p->cur_sched = next;

        uint8_t new_index = ((volatile struct rc_sched *)next)->index;
        if (old_index < new_index)
            p->lower_sched_time = p->ampdu_update_time;
        else if (old_index > new_index)
            p->up_sched_time = p->ampdu_update_time;
        goto reset;
    }

    uint8_t per = (uint8_t)((p->per_packets << 7) / attempts);
    uint32_t updates = trc_ctl.update_count + 1u;
    p->update_time = now;
    sched = p->cur_sched;
    trc_ctl.update_count = updates;

    uint8_t previous_per = p->per_avg;
    p->per = per;
    if (previous_per == 0) {
        unsigned initial_per = (3u * sched->per_threshold + 128u) >> 2;
        p->per_avg = (uint8_t)(per > initial_per
                               ? (per + initial_per) >> 1
                               : initial_per);
        goto reset;
    }

    unsigned average = ((unsigned)previous_per + per) >> 1;
    uint32_t since_up;
    p->per_avg = (uint8_t)average;
    since_up = trc_calc_duration_rv32(now, p->up_sched_time);

    if (TRC_PER_IS_GOOD(trc, average) && since_up > p->probe_interval) {
        if (sched->tries[0].rate == 0 && p->rate_floor == 1u)
            p->rate_floor = 0;
        rcUpSched(trc);
        goto reset;
    }

    uint8_t flags = sched->flags;
    unsigned probing = flags & RC_SCHED_PROBING;
    if (!probing && (updates & 3u) != 0)
        goto reset;

    uint8_t rate = sched->tries[0].rate;
    uint8_t snr = (uint8_t)p->ack_snr_avg;
    int margin = rssi_margin(snr, rate);
    int threshold = (int)sched->per_threshold - (int)(uint8_t)((uint32_t)margin >> 1);

    if ((int)average < threshold) {
        if (probing) {
            uint32_t interval = p->probe_interval;
            if (interval <= 3999999u)
                p->probe_interval = interval << 1;
        }

        uint32_t since_down = trc_calc_duration_rv32(now, p->lower_sched_time);
        if (since_down > 125000u && since_up > 125000u) {
            if (rate == 0 || rate == 41u || rate == 42u)
                p->rate_floor = 1;
            rcLowerSched(trc, 1);
        }
    } else {
        if (rate == 0 ? p->rx_snr_avg <= 10 : rate == 41u || rate == 42u)
            p->rate_floor = 1;

        if (probing) {
            sched->flags = (uint8_t)(flags & ~RC_SCHED_PROBING);
            p->probe_interval = TRC_PROBE_INTERVAL_US;
        }
    }

reset:
    p->per_packets = 0;
    p->per_attempts = 0;
    p->tx_done_count = 0;
}
