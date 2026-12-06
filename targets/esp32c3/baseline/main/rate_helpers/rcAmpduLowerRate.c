/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/mac_regs.h"
#include "pp/trc.h"

extern uint8_t TRC_AMPDU_PER_DOWN_THRESHOLD(struct trc *);
extern void trcStopAmpdu(struct trc *);
extern void rcClearCurAMPDUSched(struct trc *);
extern uint16_t rx11NRate2AMPDULimit(uint8_t);
extern void rcSetTxAmpduLimit(struct trc *, uint16_t);

void rcAmpduLowerRate(struct trc *trc, uint8_t index)
{
    if (index == trc_ctl.ampdu_floor_idx) {
        uint8_t threshold = TRC_AMPDU_PER_DOWN_THRESHOLD(trc);
        if ((unsigned)trc->ampdu_per_avg + 20u < (unsigned)threshold) {
            trcStopAmpdu(trc);
            return;
        }
    } else {
        unsigned next = (uint8_t)(index + 1u);

        trc->ampdu_streak = 0;
        trc->ampdu_lower_time = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);

        uint8_t rate = trc->sched_table[next].tries[0].rate;
        trc->ampdu_rate = rate;
        rcSetTxAmpduLimit(trc, rx11NRate2AMPDULimit(rate));
    }

    rcClearCurAMPDUSched(trc);
}
