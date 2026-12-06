/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/offchan.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int chm_start_op(void *, uint32_t, uint32_t, void *, void *, void *);
extern void offchan_txop_start(uint8_t *);
extern void offchan_txop_end(void *, uint32_t);

void offchan_action_tx_sess_handler(struct offchan_tx_session *session, uint32_t state)
{
    if (state > 1u) {
        wifi_log(1u, 2u, 4u, "Offchan action tx operation was cancelled");
        if (session == NULL)
            return;
    } else {
        uint8_t channel[2];

        channel[0] = session->channel;
        uint32_t wait_time_ms = session->wait_time_ms;
        channel[1] = (uint8_t)session->sec_channel;
        g_offchan_ctx.tx_in_progress = 1u;

        if (chm_start_op(channel, 0u, wait_time_ms,
                         (void *)offchan_txop_start,
                         (void *)offchan_txop_end, session->req) != 0) {
            offchan_txop_end(session->req, 4u);
            wifi_log(1u, 2u, 1u, "Offchan action tx operation start failed");
        } else {
            wifi_log(1u, 2u, 4u, "Offchan action tx operation started");
        }
    }

    g_osi_funcs_p->_free(session);
}
