/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

void trcAmpduSetState(struct trc *trc, uint8_t state)
{
    const unsigned int mask = trc->ampdu_tid_mask;

    for (unsigned int tid = 0; tid < 8; ++tid) {
        if ((mask >> tid) & 1u)
            trc->tid_ampdu_state[tid] = state;
    }
}
