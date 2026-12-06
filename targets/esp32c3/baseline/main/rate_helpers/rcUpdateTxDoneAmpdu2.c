/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "pp/esf_buf.h"
#include "pp/mac_regs.h"
#include "pp/trc.h"
#include "pp/wdev.h"

/* wDevCtrl (struct wdev_ctrl) under the word-typed declaration this body
   has always used. */
extern uint32_t trc_wdev_ctrl __asm__("wDevCtrl");

extern void rcUpdateAckSnr(struct trc *, int8_t);
extern uint8_t TRC_AMPDU_PER_DOWN_THRESHOLD(struct trc *);
extern uint8_t TRC_AMPDU_PER_UP_THRESHOLD(struct trc *);
extern uint16_t rx11NRate2AMPDULimit(uint8_t);
extern void rcSetTxAmpduLimit(struct trc *, uint16_t);
extern void rcClearCurAMPDUSched(struct trc *);

/* The call sites use full RV32 registers for these arguments and result. */
extern void rcAmpduLowerRate(struct trc *, uint32_t, uint32_t);
extern uint32_t trc_calc_duration(uint32_t, uint32_t);

/* Retail calls trc.rate_to_sched_idx with full-register argument and result. */
typedef uint32_t (*rate_index_fn)(uint32_t);

static rate_index_fn rate_index(const struct trc *trc)
{
    return (rate_index_fn)(void (*)(void))trc->rate_to_sched_idx;
}

/*
 * tx_done is the completed frame's struct esf_txdesc.  Its word-1 bytes are
 * the AMPDU completion view here; the LMAC retry path uses the same bytes as
 * the ordinary-frame rate/short/long retry counters.
 */
void rcUpdateTxDoneAmpdu2(struct trc *trc, const struct esf_txdesc *tx_done,
                          uint32_t length)
{
    const uint8_t *d = (const uint8_t *)tx_done;
    uint32_t tail = tx_done->ampdu_tail;
    uint32_t failed = tx_done->ampdu_failed;
    uint32_t selector = tx_done->word1 & 15u;

    if (tail == 0 || trc->cur_sched == NULL ||
        trc->tx_ampdu_state != TRC_TX_AMPDU_OPERATIONAL ||
        (trc->rc_flags & TRC_RC_FIX_AMPDU_RATE))
        return;

    uint32_t units = (length + 2047u) >> 11;
    uint32_t retries = tx_done->ampdu_attempts;
    uint32_t total;

    if (d[offsetof(struct esf_txdesc, tx_status)] == 1) {
        total = units * retries + tail;
        if (!(trc->ampdu_flags & TRC_HOLD_ACK_SNR)) {
            const uint8_t *bias =
                (const uint8_t *)((uintptr_t)&trc_wdev_ctrl +
                                  offsetof(struct wdev_ctrl, rssi_offset));
            rcUpdateAckSnr(trc, (int8_t)(uint8_t)(d[offsetof(struct esf_txdesc, ack_snr)] + *bias));
        }
    } else if (failed != 0) {
        total = (uint16_t)(units * (retries - 1u) + tail);
    } else {
        total = units * retries;
    }

    if (total < failed)
        return;

    uint32_t failed_sum = trc->ampdu_failed;
    if (failed_sum + failed >= 0x02000000u) {
        uint32_t total_sum = trc->ampdu_total;
        trc->ampdu_failed = failed_sum >> 1;
        trc->ampdu_total = total_sum >> 1;
    }
    trc->ampdu_failed += failed;
    trc->ampdu_total += total;

    rate_index_fn to_index = rate_index(trc);
    uint32_t index = to_index(trc->ampdu_rate);
    uint8_t streak = trc->ampdu_streak;

    if (failed == 0) {
        uint32_t accumulated = trc->ampdu_streak_frames + total;
        streak = (uint8_t)(streak + 1u);
        uint32_t target = index + streak;
        trc->ampdu_streak = streak;
        to_index = rate_index(trc);
        trc->ampdu_streak_frames = (uint8_t)accumulated;
        uint32_t limit = to_index(16);

        /* This comparison is signed, including when target wraps. */
        if ((limit ^ 0x80000000u) < (target ^ 0x80000000u) &&
            index < trc_ctl.ampdu_floor_idx)
            goto lower_rate;
        if (trc->ampdu_streak > 8 || trc->ampdu_streak_frames > 64)
            goto lower_rate;
    } else if (streak != 0) {
        trc->ampdu_streak = 0;
        return;
    }

    /* RV32 DIV returns all ones for a zero divisor. */
    uint32_t sample = total != 0 ? (failed << 7) / total : UINT32_MAX;
    uint32_t down = TRC_AMPDU_PER_DOWN_THRESHOLD(trc);
    if (sample > down)
        trc->ampdu_streak_frames = 0;

    uint32_t window_total = trc->ampdu_total;
    uint32_t now = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    uint32_t window_start = trc->ampdu_update_time;
    if (window_total == 0)
        return;
    if (window_total < 500u &&
        trc_calc_duration(now, window_start) < 100000u)
        return;

    uint32_t updates = trc->ampdu_update_count;
    uint32_t previous = trc->ampdu_per_avg;
    trc->ampdu_update_time = now;
    trc->ampdu_update_count = updates + 1u;

    uint32_t measured = (uint8_t)((trc->ampdu_failed << 7) / window_total);
    trc->ampdu_per = (uint8_t)measured;

    if (previous == 0) {
        uint32_t initial = (uint8_t)((3u * down + 128u) >> 2);
        trc->ampdu_per_avg = (uint8_t)(initial < measured
                                       ? (initial + measured) >> 1 : initial);
    } else {
        uint32_t smoothed = (3u * previous + measured) >> 2;
        trc->ampdu_per_avg = (uint8_t)smoothed;
        uint8_t probing = trc->ampdu_probing;

        if (smoothed < down && previous < down) {
            if (probing != 0) {
                uint32_t interval = trc->probe_interval;
                if (interval < 4000000u)
                    trc->probe_interval = interval << 1;
            }
            if (trc_calc_duration(now, trc->ampdu_lower_time) > 100000u)
                goto lower_rate;
        } else if (probing != 0) {
            trc->ampdu_probing = 0;
            trc->probe_interval = TRC_PROBE_INTERVAL_US;
        } else if (trc->highest_rate_idx != index) {
            uint32_t up = TRC_AMPDU_PER_UP_THRESHOLD(trc);
            if (up < smoothed && up < previous) {
                uint32_t elapsed = trc_calc_duration(now, trc->ampdu_probe_time);
                if (trc->probe_interval < elapsed) {
                    uint8_t higher = (uint8_t)(index - 1u);
                    uint32_t probe_start = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
                    trc->ampdu_streak = 0;
                    trc->ampdu_probe_time = probe_start;
                    uint8_t rate = trc->sched_table[higher].tries[0].rate;
                    trc->ampdu_probing = 1;
                    trc->ampdu_rate = rate;
                    rcSetTxAmpduLimit(trc, rx11NRate2AMPDULimit(rate));
                    rcClearCurAMPDUSched(trc);
                    return;
                }
            }
        }
    }

    trc->ampdu_failed = 0;
    trc->ampdu_total = 0;
    trc->reserved_48 = 0;
    return;

lower_rate:
    rcAmpduLowerRate(trc, index, selector);
}
