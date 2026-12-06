/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/trc.h"

void rcClearCurSched(struct trc *trc)
{
    trc->cur_sched->flags = 0;
    trc->probe_interval = TRC_PROBE_INTERVAL_US;
    trc->per_packets = 0;
    trc->per_attempts = 0;
    trc->tx_done_count = 0;
    trc->per = 0;
    trc->per_avg = 0;
    trc->retry_penalty = 0;
}
