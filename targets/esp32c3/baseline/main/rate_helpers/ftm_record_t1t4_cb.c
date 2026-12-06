/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ftm.h"

extern struct ftm_resp_session *ftm_get_resp_session_for_peer(const uint8_t *);
extern void ftm_free_resp_session(struct ftm_resp_session *);

/* Hardware timestamps count 1562.5 pSec ticks; convert them to pSec. */
static uint64_t ftm_ticks_to_psec(uint64_t ticks)
{
    return ticks * UINT64_C(1562) + (ticks >> 1);
}

/*
 * Responder timestamp callback (ic_register_ftm_callbacks): t1 is the
 * departure of the FTM with this dialog token, t4 the arrival of its ACK.
 * A zero token ends the session.
 */
void ftm_record_t1t4_cb(const uint8_t *peer, uint8_t token,
                        uint64_t t1, uint64_t t4, int8_t rssi)
{
    struct ftm_resp_session *session = ftm_get_resp_session_for_peer(peer);
    if (session == NULL)
        return;

    if (token == 0) {
        ftm_free_resp_session(session);
        return;
    }

    volatile struct ftm_resp_session *s = session;
    if (t1 == 0) {
        s->dialog_token = token;
        return;
    }

    uint32_t adjustment = (uint32_t)s->phy_comp;
    s->rssi = rssi;

    uint64_t t1_psec = ftm_ticks_to_psec(t1 + adjustment);
    s->t1 = t1_psec;

    uint64_t t4_psec = ftm_ticks_to_psec(t4);
    int32_t offset = *(const volatile int32_t *)&g_t1_offset_psec;
    s->t4 = t4_psec;

    if (offset != 0) {
        uint64_t corrected_t1 = t1_psec + (uint64_t)(int64_t)offset;
        if (corrected_t1 != t4_psec)
            s->t1 = corrected_t1;
    }

    s->dialog_token = token;
    s->follow_up_token = token;
}
