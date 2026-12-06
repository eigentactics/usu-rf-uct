/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/chm.h"

int chm_is_at_home_channel(void)
{
    const struct chm_state *chm = g_chm;
    return chm->home_chan[0] == chm->cur_chan[0];
}
