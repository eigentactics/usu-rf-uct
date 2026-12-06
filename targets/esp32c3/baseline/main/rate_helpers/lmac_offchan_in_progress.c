/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t offchan_tx_progress_in;

uint8_t lmac_offchan_in_progress(void)
{
    return offchan_tx_progress_in;
}
