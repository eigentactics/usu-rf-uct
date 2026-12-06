/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/chm.h"

struct chm_chan_info *chm_get_chan_info(uint8_t channel)
{
    if (channel < 1u || channel > 14u)
        return NULL;

    return &g_chm->channels[channel - 1u];
}
