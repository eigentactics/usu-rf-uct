/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ftm.h"
#include "net80211/osi_funcs.h"

extern int ftm_resp_allocate_para(struct ftm_resp_session *,
                                  const struct ieee80211_ftm_params *);
extern int ftm_add_resp_session(struct ftm_resp_session *);
extern void *chm_get_home_channel(void);
extern int ftm_get_phy_comp(uint32_t, void *, uint8_t);

/* Keep the peer copy as a call to the external memcpy symbol. */
extern void *ftm_peer_copy(void *, const void *, size_t) __asm__("memcpy");

/*
 * *status is the FTM status indication for the reply: 0 when no reply can
 * be sent (allocation failure), FTM_STATUS_IND_SUCCESSFUL with the new
 * session, FTM_STATUS_IND_INCAPABLE or FTM_STATUS_IND_FAILED otherwise.
 */
struct ftm_resp_session *
ftm_create_responder_session(uint8_t *status, const uint8_t *peer,
                             const struct ieee80211_ftm_params *request)
{
    struct ftm_resp_session *session = g_osi_funcs_p->_wifi_zalloc(sizeof *session);
    if (session == NULL) {
        *status = 0;
        return NULL;
    }

    ftm_peer_copy(session->peer, peer, 6);

    if (ftm_resp_allocate_para(session, request) != 0) {
        *status = FTM_STATUS_IND_INCAPABLE;
    } else if (ftm_add_resp_session(session) != 0) {
        *status = FTM_STATUS_IND_FAILED;
    } else {
        void *channel = chm_get_home_channel();
        int comp = ftm_get_phy_comp(1, channel, session->use_ht40);

        uint32_t bursts = session->bursts_left;
        session->dialog_token = 5;
        session->initial_token = 5;
        uint32_t per_burst = session->ftms_per_burst;
        session->phy_comp = comp;
        session->total_ftms = per_burst * bursts;
        *status = FTM_STATUS_IND_SUCCESSFUL;
        return session;
    }

    g_osi_funcs_p->_free(session);
    return NULL;
}
