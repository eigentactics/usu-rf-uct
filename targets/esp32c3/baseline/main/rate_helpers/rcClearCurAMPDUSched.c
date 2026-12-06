/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/trc.h"

void rcClearCurAMPDUSched(struct trc *trc)
{
    trc->cur_sched->flags = 0;
    trc->probe_interval = TRC_PROBE_INTERVAL_US;
    trc->ampdu_failed = 0;
    trc->ampdu_total = 0;
    trc->reserved_48 = 0;
    trc->ampdu_per = 0;
    trc->ampdu_per_avg = 0;
    trc->ampdu_streak_frames = 0;
    trc->ampdu_update_count = 0;
}
