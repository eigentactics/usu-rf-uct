/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ftm.h"

extern struct ftm_resp_session *ftm_get_resp_session_for_peer(const uint8_t *);
extern void ftm_free_resp_session(struct ftm_resp_session *);

void ftm_responder_on_peer_leave(const uint8_t *peer)
{
    struct ftm_resp_session *session = ftm_get_resp_session_for_peer(peer);
    if (session != NULL)
        ftm_free_resp_session(session);
}
