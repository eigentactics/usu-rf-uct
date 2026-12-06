/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ftm.h"
#include "net80211/ic.h"
#include "net80211/offchan.h"
#include "net80211/wifi_defs.h"

extern void *chm_get_current_channel(void);
extern uint32_t chm_get_band_from_chan(uint8_t);
extern void chm_set_snd_chan(void *);
extern int ftm_get_phy_comp(uint32_t, void *, uint8_t);
extern int ftm_initiator_negotiate_session(struct ftm_initiator_session *);
extern uint32_t ftm_burst_dur_to_usec(uint8_t);
extern int offchan_roc_req(struct offchan_roc_req *, uint32_t);

/*
 * Negotiate on the current channel, or first request a remain-on-channel
 * dwell on the responder's channel; roc_op_start() then negotiates through
 * ftm_initiator_offchan_negotiate_sess().
 */
int ftm_initiator_start_session(struct ftm_initiator_session *session)
{
    uint8_t off_channel = session->offchan;
    session->first_token = 0;

    if (off_channel == 0) {
        void *channel = chm_get_current_channel();
        session->phy_comp = ftm_get_phy_comp(0, channel, session->use_ht40);
        return ftm_initiator_negotiate_session(session);
    }

    _Alignas(uint32_t) uint8_t channel[2] = { session->channel, 0 };
    uint32_t band = chm_get_band_from_chan(channel[0]);

    if (g_ic.sta_phybw[band == WIFI_BAND_2G ? 0 : 1] == WIFI_BW40) {
        chm_set_snd_chan(channel);

        uint32_t primary = channel[0];
        if (channel[1] == WIFI_SECOND_CHAN_ABOVE)
            session->use_ht40 = (primary - 1u < 9u);
        else if (channel[1] == WIFI_SECOND_CHAN_BELOW)
            session->use_ht40 = (primary - 5u < 9u);
        else
            session->use_ht40 = 0;
    }

    session->phy_comp = ftm_get_phy_comp(0, channel, session->use_ht40);

    uint32_t duration_us = ftm_burst_dur_to_usec((uint8_t)session->burst_duration);
    struct offchan_roc_req request;
    memset(&request, 0, sizeof request);
    request.type = OFFCHAN_ROC_REQ;
    request.channel = channel[0];
    request.sec_channel = channel[1];
    request.wait_time_ms = duration_us / 1000u + 30u;

    return offchan_roc_req(&request, OFFCHAN_TRIGGER_FTM);
}
