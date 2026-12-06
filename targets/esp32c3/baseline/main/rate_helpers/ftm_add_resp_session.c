/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ftm.h"

extern uint32_t ic_get_random(void);
extern struct ftm_resp_session *ftm_get_resp_session_by_cookie(uint32_t);

int ftm_add_resp_session(struct ftm_resp_session *session)
{
    unsigned int slot;
    uint32_t cookie;

    /* An ASAP session is only accepted while no other session exists. */
    for (slot = 0; slot < FTM_RESP_MAX_SESSIONS; ++slot) {
        if (ftm_resp_ctx[slot] != NULL && session->asap != 0)
            return -1;
    }

    for (slot = 0; slot < FTM_RESP_MAX_SESSIONS; ++slot) {
        if (ftm_resp_ctx[slot] == NULL)
            break;
    }
    if (slot == FTM_RESP_MAX_SESSIONS)
        return -1;

    cookie = ic_get_random();
    if (ftm_get_resp_session_by_cookie(cookie) != NULL) {
        cookie = ic_get_random();
        if (ftm_get_resp_session_by_cookie(cookie) != NULL)
            return -1;
    }

    ftm_resp_ctx[slot] = session;
    session->cookie = cookie;
    return 0;
}
