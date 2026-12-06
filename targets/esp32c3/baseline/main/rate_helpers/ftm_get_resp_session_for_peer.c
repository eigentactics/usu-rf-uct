/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>
#include "net80211/ftm.h"

struct ftm_resp_session *ftm_get_resp_session_for_peer(const uint8_t *peer)
{
    for (size_t i = 0; i < FTM_RESP_MAX_SESSIONS; ++i) {
        struct ftm_resp_session *session = ftm_resp_ctx[i];

        if (session != NULL && memcmp(peer, session->peer, 6) == 0)
            return session;
    }

    return NULL;
}
