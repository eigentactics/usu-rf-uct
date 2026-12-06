/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/chm.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void chm_set_current_channel(const uint8_t *);

void chm_return_home_channel(void)
{
    const struct chm_state *const chm = g_chm;

    wifi_log(1u, 8u, 5u, "back home chan=<%u,%u>, current chan=<%u,%u>",
             (unsigned)chm->home_chan[0], (unsigned)chm->home_chan[1],
             (unsigned)chm->cur_chan[0], (unsigned)chm->cur_chan[1]);

    if (chm->home_chan[0] != chm->cur_chan[0] ||
        chm->home_chan[1] != chm->cur_chan[1])
        chm_set_current_channel(chm->home_chan);
}
