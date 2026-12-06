/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "pp/esf_buf.h"
#include "pp/trc.h"

/* Fills the struct rc_sched pointer at txdesc byte 28 and the rate at 12. */
void rcSetBarRate(struct esf_txdesc *txdesc, uint8_t rate)
{
    uint8_t *tx = (uint8_t *)txdesc;
    struct rc_sched *sched = rate == 0 ? &rc11BSchedTbl[3] : BAROFDMSched;

    memcpy(tx + 28, &sched, sizeof sched);
    tx[12] = sched->tries[0].rate;
}
