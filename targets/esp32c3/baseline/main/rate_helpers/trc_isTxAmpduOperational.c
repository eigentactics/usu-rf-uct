/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/trc.h"

int trc_isTxAmpduOperational(const struct trc *trc)
{
    return trc->tx_ampdu_state == TRC_TX_AMPDU_OPERATIONAL;
}
