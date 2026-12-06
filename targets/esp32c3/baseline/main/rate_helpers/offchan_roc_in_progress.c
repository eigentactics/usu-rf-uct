/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/offchan.h"

uint8_t offchan_roc_in_progress(void)
{
    return g_offchan_ctx.roc_in_progress;
}
