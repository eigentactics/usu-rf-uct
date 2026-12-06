/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ftm.h"
#include "pp/mac_regs.h"

extern struct ftm_resp_session *ftm_get_resp_session_for_peer(const uint8_t *);
extern void ftm_free_resp_session(struct ftm_resp_session *);

/*
 * FTM frame body offsets from the start of the 802.11 header: dialog
 * token, follow-up dialog token, TOD and TOA (6-byte LE fields), and the
 * status byte of the FTM Parameters element that follows the 20-byte
 * fixed part.
 */
#define FTM_FRM_DIALOG_TOKEN   26
#define FTM_FRM_FOLLOW_UP      27
#define FTM_FRM_TOD            28
#define FTM_FRM_TOA            34
#define FTM_FRM_PARAMS_STATUS  46

static void store_u16(uint8_t *p, uint16_t value)
{
    __builtin_memcpy(p, &value, sizeof value);
}

static void store_u32(uint8_t *p, uint32_t value)
{
    __builtin_memcpy(p, &value, sizeof value);
}

/*
 * Transmit hook (ic_register_ftm_callbacks) for an outgoing FTM: fill in
 * the dialog tokens and the t1/t4 of the previous FTM. An initial FTM
 * sent more than 10 ms after its request is marked failed and not retried,
 * and its session ends.
 */
void ftm_set_t1t4_cb(struct net80211_ebuf *eb)
{
    uint8_t *frame = eb->desc->buf;
    struct net80211_txdesc *tx = eb->txdesc;

    if (tx->flags & NET80211_TXDESC_PREFIXED)
        frame += 8;

    struct ftm_resp_session *session =
        ftm_get_resp_session_for_peer(frame + 4);  /* addr1 */
    uint32_t length = eb->len;
    if (session == NULL)
        return;

    if (frame[FTM_FRM_DIALOG_TOKEN] == 5) {
        uint32_t now = *(volatile const uint32_t *)(uintptr_t)WIFI_MAC_CLOCK_REG;
        uint32_t elapsed = now - session->request_time;
        if (elapsed <= UINT32_C(10000))
            return;

        if (length - UINT32_C(24) <= UINT32_C(10))
            return;

        uint8_t status = frame[FTM_FRM_PARAMS_STATUS];
        if ((status & FTM_STATUS_IND_MASK) != FTM_STATUS_IND_SUCCESSFUL)
            return;

        frame[FTM_FRM_PARAMS_STATUS] = (uint8_t)((status & 0x80u) | 7u);
        ftm_free_resp_session(session);
        tx = eb->txdesc;
        tx->flags |= NET80211_TXDESC_NO_RETRY;
    }

    uint8_t token = frame[FTM_FRM_DIALOG_TOKEN];
    if (token != 0)
        return;

    uint8_t previous = session->follow_up_token;
    unsigned count = (uint8_t)session->total_ftms;
    frame[FTM_FRM_FOLLOW_UP] = previous;
    count += session->asap == 0 ? 5u : 4u;

    uint8_t sequence = session->dialog_token;
    int last = (int)(uint8_t)count - 1;
    if ((int)sequence != last) {
        token = (uint8_t)(sequence + 1u);
        session->dialog_token = token;
    }
    frame[FTM_FRM_DIALOG_TOKEN] = token;

    uint32_t t1_lo = (uint32_t)session->t1;
    uint32_t t1_hi = (uint32_t)(session->t1 >> 32);
    if ((t1_lo | t1_hi) == 0)
        return;

    uint32_t t4_lo = (uint32_t)session->t4;
    uint32_t t4_hi = (uint32_t)(session->t4 >> 32);
    if ((t4_lo | t4_hi) == 0)
        return;

    store_u32(frame + FTM_FRM_TOD, t1_lo);
    store_u16(frame + FTM_FRM_TOD + 4, (uint16_t)t1_hi);
    store_u32(frame + FTM_FRM_TOA, t4_lo);
    store_u16(frame + FTM_FRM_TOA + 4, (uint16_t)t4_hi);
}
