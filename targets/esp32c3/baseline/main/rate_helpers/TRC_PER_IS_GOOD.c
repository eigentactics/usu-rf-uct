/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

extern int rssi_margin(uint8_t, uint8_t);

int TRC_PER_IS_GOOD(const struct trc *trc, uint32_t per)
{
    const struct rc_sched *sched = trc->cur_sched;
    const uint32_t margin = (uint32_t)rssi_margin((uint8_t)trc->ack_snr_avg,
                                                  sched->tries[0].rate);
    const uint32_t limit = sched->per_threshold;

    if (limit == 0u)
        return per > 90u - margin;

    if (per <= 100u - margin)
        return 0;

    if (limit <= 64u)
        return 1;

    return per > (limit + 2u) - margin;
}
