/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "pp/esf_buf.h"
#include "pp/trc.h"

extern void wifi_assert(int, const char *, const char *, uint32_t);

/*
 * Picks the rate for the current ordinary-frame attempt.  The LMAC retry
 * view's rate-attempt and short-retry counters select the later count; byte
 * 12 takes the rate and the word at 28 is the frame's struct rc_sched.
 */
void rcGetRate(const struct trc *trc, struct esf_txdesc *txdesc)
{
    uint8_t *tx = (uint8_t *)txdesc;
    const uint32_t flags = txdesc->word0;
    const uint8_t count5 = txdesc->rate_attempts;
    const uint8_t count6 = txdesc->short_retry;

    if ((flags & UINT32_C(0x00400000)) != 0 || trc == NULL)
        return;

    if ((trc->rc_flags & (TRC_RC_FIX_RATE | TRC_RC_FIX_RATE_OTHER)) != 0 &&
        (flags & ESF_TXDESC_HDR_ONLY) == 0) {
        tx[12] = trc->fix_rate[(flags & 8u) != 0 ? 0 : 1];
        return;
    }

    const uint8_t count = count5 > count6 ? count5 : count6;
    const struct rc_sched *sched;
    memcpy(&sched, tx + 28, sizeof sched);
    wifi_assert(sched != NULL, "trc.c", "rcGetRate", 0x96bu);

    uint8_t cumulative = 0;
    for (unsigned i = 0; i < 4; ++i) {
        cumulative = (uint8_t)(cumulative + sched->tries[i].count);
        if (count < cumulative) {
            tx[12] = sched->tries[i].rate;
            return;
        }
    }
}
