/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/trc.h"

void trc_SetTxAmpduState(struct trc *trc, uint8_t state)
{
    trc->tx_ampdu_state = state;
}
