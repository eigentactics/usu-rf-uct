/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/trc.h"

void rcClearCurStat(struct trc *trc)
{
    trc->per_packets = 0;
    trc->per_attempts = 0;
    trc->tx_done_count = 0;
}
