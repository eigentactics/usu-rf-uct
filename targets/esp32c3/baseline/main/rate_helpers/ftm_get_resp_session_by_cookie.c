/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ftm.h"

struct ftm_resp_session *ftm_get_resp_session_by_cookie(uint32_t cookie)
{
    for (size_t i = 0; i < FTM_RESP_MAX_SESSIONS; ++i) {
        struct ftm_resp_session *session = ftm_resp_ctx[i];

        if (session != NULL && session->cookie == cookie)
            return session;
    }

    return NULL;
}
