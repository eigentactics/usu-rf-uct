/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/chm.h"
#include "net80211/osi_funcs.h"

extern void *g_wifi_global_lock;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern struct chm_chan_info *chm_get_chan_info(uint8_t);
extern void ic_set_current_channel(const uint8_t *);
extern void chm_phy_change_channel(uint16_t, int);

void chm_set_current_channel(const uint8_t *channel)
{
    uint8_t ch_num = channel[0];
    if (ch_num < 1 || ch_num > 14) {
        wifi_log(1, 8, 1, "invalid channel, ch_num:%d", (int)ch_num);
        return;
    }

    const struct chm_chan_info *info = chm_get_chan_info(ch_num);
    if (info == NULL) {
        wifi_log(1, 8, 1, "invalid channel info, ch_num:%d", (int)ch_num);
        return;
    }

    uint16_t freq = info->freq;
    ic_set_current_channel(channel);

    uint8_t secondary = channel[1];
    ch_num = channel[0];

    int bw;
    if (secondary == 2 && ch_num >= 5 && ch_num <= 13) {
        freq = (uint16_t)(freq - 10);
        wifi_log(1, 8, 5, "ht40d freq=%d, chan=%d", (int)freq, (int)ch_num);
        bw = 3;
    } else if (secondary == 1 && ch_num >= 1 && ch_num <= 9) {
        freq = (uint16_t)(freq + 10);
        wifi_log(1, 8, 5, "ht40u freq=%d, chan=%d", (int)freq, (int)ch_num);
        bw = 2;
    } else {
        wifi_log(1, 8, 5, "ht20 freq=%d, chan=%d", (int)freq, (int)ch_num);
        bw = !g_osi_funcs_p->_env_is_chip();
    }

    chm_phy_change_channel(freq, bw);

    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

    ch_num = channel[0];
    struct chm_state *chm = g_chm;
    void *unlock_arg = g_wifi_global_lock;
    chm->cur_chan[0] = ch_num;
    chm->cur_chan[1] = channel[1];

    g_osi_funcs_p->_mutex_unlock(unlock_arg);
}
