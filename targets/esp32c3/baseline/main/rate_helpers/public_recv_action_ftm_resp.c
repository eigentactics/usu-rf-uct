/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ftm.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ftm_initiator_session_end(void);
extern void ftm_initiator_session_abort(uint32_t);
extern int ftm_initiator_process_resp(const struct ieee80211_ftm_params *, uint32_t);
extern void ftm_request_timeout(void *);

/* Element ID extension 9: FTM Synchronization Information (responder TSF). */
#define IEEE80211_ELEMID_EXTENSION      255u
#define IEEE80211_ELEMID_EXT_FTM_SYNC   9u

/*
 * FTM frame body (from the category byte): category, action, dialog
 * token, follow-up dialog token, TOD (6 bytes), TOA (6), TOD error (2),
 * TOA error (2), then elements.
 */
#define FTM_BODY_DIALOG_TOKEN 2
#define FTM_BODY_FOLLOW_UP    3
#define FTM_BODY_TOD          4
#define FTM_BODY_TOA          10
#define FTM_BODY_ELEMENTS     20

static uint32_t ftm_read_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t ftm_read_le32(const uint8_t *p)
{
    return ftm_read_le16(p) | (ftm_read_le16(p + 2) << 16);
}

/* TOD and TOA are 6-byte little-endian fields. */
static uint64_t ftm_read_le48(const uint8_t *p)
{
    uint32_t high = ftm_read_le16(p + 4);
    uint32_t low = ftm_read_le32(p);
    return ((uint64_t)high << 32) | low;
}

/* Fine Timing Measurement frame (Public Action 33) at the initiator. */
int public_recv_action_ftm_resp(void *ni, const uint8_t *header,
                                const uint8_t *body, const uint8_t *end)
{
    struct ftm_initiator_session *session = s_ftm_initiator;
    const struct ieee80211_ftm_params *params = NULL;
    uint32_t responder_tsf = 0;

    (void)ni;
    (void)header;

    if (session == NULL || session->state == FTM_INITIATOR_IDLE)
        return 0;

    for (const uint8_t *ie = body + FTM_BODY_ELEMENTS; ; ie += (unsigned)ie[1] + 2u) {
        uintptr_t remaining = (uintptr_t)end - (uintptr_t)ie;
        if (remaining <= 1)
            break;

        unsigned length = ie[1];
        unsigned id = ie[0];
        if (remaining < length + 2u) {
            wifi_log(1, 32, 1, "Invalid IE length - %d for IE Tagged 0x%x", (int)length, id);
            break;
        }

        switch (id) {
        case 39:    /* Measurement Report (LCI/civic) */
        case 221:   /* vendor specific */
            break;
        case IEEE80211_ELEMID_FTM_PARAMS:
            params = (const struct ieee80211_ftm_params *)(ie + 2);
            session->asap = (uint8_t)((params->asap & FTM_ASAP) != 0);
            if (session->bursts_exp != 0)
                session->bursts_exp = params->burst & FTM_BURST_EXP_MASK;
            break;
        case IEEE80211_ELEMID_EXTENSION:
            if (ie[2] == IEEE80211_ELEMID_EXT_FTM_SYNC)
                responder_tsf = ftm_read_le32(ie + 3);
            break;
        default:
            wifi_log(1, 32, 1, "Unknown Element Id - 0x%x!", id);
            break;
        }
    }

    if (session->asap != 0 || s_ftm_initiator->state == FTM_INITIATOR_RUNNING) {
        if (body[FTM_BODY_DIALOG_TOKEN] == 0) {
            ftm_initiator_session_end();
            return 0;
        }

        /* The follow-up token names the FTM whose t1/t4 this frame carries. */
        uint8_t token = body[FTM_BODY_FOLLOW_UP];
        if (token != 0) {
            unsigned index = (uint8_t)(token - session->first_token);
            if (index >= session->msmt_count)
                return 0;

            struct ftm_report_entry *records = session->report;
            if (records == NULL)
                return 0;

            struct ftm_report_entry *record = &records[index];
            if (record->dlog_token == 0) {
                record->dlog_token = token;
                record->t1 = ftm_read_le48(body + FTM_BODY_TOD);
                record->t4 = ftm_read_le48(body + FTM_BODY_TOA);
                ++session->report_count;
            }
            ++session->ftm_count;
        }
    }

    if (session->state == FTM_INITIATOR_RUNNING) {
        if ((uint32_t)session->report_count == session->msmt_count - 1u)
            ftm_initiator_session_end();
        return 0;
    }

    if (params == NULL)
        return 0;

    unsigned status = params->status & FTM_STATUS_IND_MASK;
    if (status == FTM_STATUS_IND_SUCCESSFUL) {
        if (ftm_initiator_process_resp(params, responder_tsf) != 0)
            ftm_initiator_session_abort(FTM_STATUS_FAIL);
        return 0;
    }

    /* "Failed" with a 1-3 s retry delay: request again after it. */
    unsigned retry = (params->status >> FTM_STATUS_VALUE_SHIFT) & 31u;
    if (status == FTM_STATUS_IND_FAILED && retry >= 1 && retry <= 3) {
        g_osi_funcs_p->_timer_disarm(ftm_req_expiry_timer);
        g_osi_funcs_p->_timer_done(ftm_req_expiry_timer);
        g_osi_funcs_p->_timer_setfn(ftm_req_expiry_timer,
                                    (void *)ftm_request_timeout, session);
        g_osi_funcs_p->_timer_arm(ftm_req_expiry_timer, 1000u * retry, 0);
    } else {
        ftm_initiator_session_abort(FTM_STATUS_CONF_REJECTED);
    }

    return 0;
}
