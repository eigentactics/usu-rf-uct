/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

uint8_t trc_tid_isTxAmpduOperational(const struct trc *trc, uint8_t tid)
{
    return trc->tid_ampdu_state[tid] == TRC_TX_AMPDU_OPERATIONAL;
}
