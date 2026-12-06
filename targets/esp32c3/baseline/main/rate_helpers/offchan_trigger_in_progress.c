/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/offchan.h"

extern int offchan_in_progress(void);

int offchan_trigger_in_progress(uint8_t trigger)
{
    return offchan_in_progress() != 0 && g_offchan_ctx.trigger == trigger;
}
