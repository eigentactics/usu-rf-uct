/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/trc.h"

void trc_onScanDone(struct trc *trc)
{
    trc->ampdu_flags &= ~(TRC_HOLD_RX_SNR | TRC_HOLD_ACK_SNR);
}
