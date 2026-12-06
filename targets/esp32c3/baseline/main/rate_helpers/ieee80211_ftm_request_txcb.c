/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ftm.h"

extern void ftm_initiator_session_abort(uint32_t);

/*
 * Transmit-done callback for FTM Requests (ic_register_tx_cb slot 15): an
 * action frame whose byte 26 (the trigger, after category and action) is
 * zero was the stop request, so the session is over.
 */
void ieee80211_ftm_request_txcb(struct net80211_ebuf *eb)
{
    const uint8_t *frame = eb->desc->buf;

    if ((frame[offsetof(struct net80211_frame, fc0)] & (IEEE80211_FC0_SUBTYPE_MASK | IEEE80211_FC0_TYPE_MASK)) !=
        (IEEE80211_FC0_TYPE_MGT | IEEE80211_FC0_SUBTYPE_ACTION))
        return;

    const struct ftm_initiator_session *initiator = s_ftm_initiator;
    if (initiator == NULL)
        return;

    /* the trigger byte, after the category and action bytes */
    if (initiator->state != FTM_INITIATOR_IDLE && frame[sizeof(struct net80211_frame) + 2] == 0)
        ftm_initiator_session_abort(FTM_STATUS_USER_TERM);
}
