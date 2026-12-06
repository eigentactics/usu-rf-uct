/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "pp/esf_buf.h"
#include "pp/trc.h"

extern uint32_t wifi_assert(int, const char *, const char *, uint32_t);

/* Fills the struct rc_sched pointer at txdesc byte 28 and the rate at 12.
 *
 * Void in the original, but retail leaves a0 live to the return: wifi_assert's
 * a0 (its first argument) on the fixed-rate and ampdu_flags & 8 paths, else
 * the last rate_to_sched_idx(16) result. The function's address is in the
 * wdev_funcs_init table (void-a0 caller-side scan). */
uint32_t rcGetAmpduSched(struct trc *trc, struct esf_txdesc *txdesc)
{
    uint8_t *tx = (uint8_t *)txdesc;

    uint32_t a0 = wifi_assert(1, "trc.c", "rcGetAmpduSched", 0x8cdu);

    struct rc_sched *cur = trc->cur_sched;
    memcpy(tx + 28, &cur, sizeof cur);

    if (trc->rc_flags & TRC_RC_FIX_AMPDU_RATE) {
        tx[12] = trc->fix_ampdu_rate;
        return a0;
    }

    if (trc->ampdu_flags & 8u)
        return a0;

    uint8_t base = trc->rate_to_sched_idx(trc->ampdu_rate);
    uint32_t index = (uint8_t)(base + trc->ampdu_streak);

    a0 = trc->rate_to_sched_idx(16);
    if (a0 < index) {
        a0 = trc->rate_to_sched_idx(16);
        index = a0;
    }

    tx[12] = trc->sched_table[index].tries[0].rate;
    return a0;
}
