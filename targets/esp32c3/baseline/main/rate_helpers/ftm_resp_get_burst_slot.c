/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ftm.h"

/* Pick the first of three burst slots (bits 0-2) no responder session uses. */
void ftm_resp_get_burst_slot(uint8_t *slot)
{
    unsigned used = 0;

    for (unsigned i = 0; i < FTM_RESP_MAX_SESSIONS; ++i) {
        const struct ftm_resp_session *session = ftm_resp_ctx[i];
        if (session != NULL)
            used |= session->burst_slot;
    }

    for (unsigned bit = 1; bit <= 4; bit <<= 1) {
        if ((used & bit) == 0) {
            *slot = (uint8_t)bit;
            return;
        }
    }
}
