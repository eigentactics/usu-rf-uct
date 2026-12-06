/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/mac_regs.h"
#include "pp/trc.h"

extern uint32_t rcClearCurSched(struct trc *);

/*
 * Void in the original, but retail leaves rcClearCurSched's a0 (the trc
 * pointer) untouched to the return, and rcTxUpdatePer/rcUpdateRate pass it on
 * up to the wdev_funcs_init table (void-a0 caller-side scan).
 */

uint32_t rcLowerSched(struct trc *trc, uint8_t step)
{
    uint32_t a0 = rcClearCurSched(trc);

    struct rc_sched *sched = trc->cur_sched;
    uint32_t lowest = trc->lowest_rate_idx;

    if (lowest < (uint32_t)sched->index + step)
        sched = &trc->sched_table[lowest];
    else
        sched += step;

    trc->cur_sched = sched;
    trc->lower_sched_time = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    return a0;
}
