/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/mac_regs.h"
#include "pp/trc.h"

extern uint32_t rcClearCurSched(struct trc *);

/*
 * Void in the original, but retail leaves rcClearCurSched's a0 (the trc
 * pointer) untouched to the return, and rcUpdateRate passes it on
 * up to the wdev_funcs_init table (void-a0 caller-side scan).
 */

uint32_t rcUpSched(struct trc *trc)
{
    uint32_t a0 = rcClearCurSched(trc);

    struct rc_sched *cur = trc->cur_sched;
    if (trc->highest_rate_idx < cur->index) {
        struct rc_sched *higher = cur - 1;

        trc->cur_sched = higher;
        higher->flags |= RC_SCHED_PROBING;
        trc->up_sched_time = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    }
    return a0;
}
