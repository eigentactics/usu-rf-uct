/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/chm.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"

extern void chm_set_home_channel(const uint8_t *);
extern void chm_set_current_channel(const uint8_t *);
extern void chm_end_op_timeout(void *);
extern uint8_t chm_mhz2num(uint16_t, uint32_t);
extern uint8_t ieee80211_regdomain_min_chan(uint32_t);

void chm_init(uint32_t arg)
{
    struct wifi_nvs *nvs = g_wifi_nvs;
    uint32_t mode = nvs->band_mode;
    struct chm_state *chm = g_chm;
    _Alignas(uint16_t) uint8_t channel[2] = {0, 0};

    g_ic.band_mode = (uint8_t)mode;
    chm->num_channels = 14;

    for (unsigned i = 0; i < 14; ++i) {
        struct chm_chan_info *entry = &chm->channels[i];

        entry->flags = 131;
        entry->freq = (uint16_t)(2412 + 5 * i);
        if (i == 13) {
            chm->channels[13].freq = 2484;
        }

        if (entry->num == 0) {
            entry->num = chm_mhz2num(entry->freq, 131);
        }
    }

    if (nvs->opmode == 2) {
        if (mode == 2 ||
            (mode != 1 && nvs->ap_chanisset == 0 && nvs->ap_chan5gisset != 0)) {
            channel[0] = nvs->ap_chan5g;
            channel[1] = nvs->ap_sndchan5g;
        } else {
            channel[0] = nvs->ap_chan;
            channel[1] = nvs->ap_sndchan;
        }
    } else {
        channel[0] = 1;
        if (mode == 1) {
            channel[0] = ieee80211_regdomain_min_chan(1);
        }
    }

    chm = g_chm;
    chm->op.chan.primary = UINT8_MAX;
    chm->ic = (void *)(uintptr_t)arg;

    chm_set_home_channel(channel);
    chm_set_current_channel(channel);

    g_osi_funcs_p->_timer_setfn(g_chm->min_timer, (void *)chm_end_op_timeout, (void *)0);
    g_osi_funcs_p->_timer_setfn(g_chm->max_timer, (void *)chm_end_op_timeout, (void *)(uintptr_t)1);
}
