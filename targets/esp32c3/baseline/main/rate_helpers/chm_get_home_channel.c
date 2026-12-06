/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/chm.h"

uint8_t *chm_get_home_channel(void)
{
    return g_chm->home_chan;
}
