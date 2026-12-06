/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/action.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ftm.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"
#include "pp/mac_regs.h"

extern const uint8_t ieee80211_ethbroadcast[6];

extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern struct net80211_ebuf *ieee80211_getmgtframe(uint8_t **, uint32_t, uint32_t);
extern uint64_t hal_get_tsf_time(uint32_t);
extern uint64_t ftm_resp_get_burst_inst_delay(struct ftm_resp_session *, uint64_t);
extern uint32_t ic_get_default_sched(void);
extern int ieee80211_post_hmac_tx(struct net80211_ebuf *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

#define IEEE80211_ELEMID_EXTENSION    255u
#define IEEE80211_ELEMID_EXT_FTM_SYNC 9u   /* FTM Synchronization Information */

/* Fixed part of an FTM frame: category, action, dialog token, follow-up
   token, TOD (6), TOA (6), TOD error (2), TOA error (2). */
#define FTM_FIXED_LEN     20u
#define FTM_PARAMS_IE_LEN (2u + IEEE80211_FTM_PARAMS_LEN)
#define FTM_SYNC_IE_LEN   7u
#define FTM_FRAME_LEN     (sizeof(struct net80211_frame) + FTM_FIXED_LEN)

/*
 * Build and post a Fine Timing Measurement frame (Public Action 33) from
 * the responder: a refusal when args->session is NULL, otherwise an FTM of
 * that session, optionally with its FTM Parameters and TSF synchronization.
 */
int public_send_action_ftm_resp(struct net80211_node *ni, uint32_t arg1,
                                uint32_t arg2, struct ftm_resp_action_args *args)
{
    uint8_t mac[6];
    uint8_t *cursor;
    uint32_t ifx;
    uint32_t capacity;
    struct ftm_resp_session *session;
    struct net80211_ebuf *eb;
    struct net80211_lldesc *desc;
    uint8_t *body;
    uint8_t *header;
    struct net80211_txdesc *tx;
    uint32_t flags;
    uint32_t use_ht40 = 0;
    uint32_t sched;
    uint16_t body_len;
    uint16_t seq;

    (void)arg1;
    (void)arg2;

    ifx = (uint8_t *)ni->vap != g_ic.sta_vif;
    wifi_get_macaddr(ifx, mac);

    session = args->session;
    capacity = FTM_FRAME_LEN + FTM_PARAMS_IE_LEN;   /* refusal: parameters only */
    if (session != NULL) {
        capacity = args->include_params != 0 ? FTM_FRAME_LEN + FTM_PARAMS_IE_LEN
                                             : FTM_FRAME_LEN;
        if (args->include_tsf_sync != 0)
            capacity += FTM_SYNC_IE_LEN;
    }

    eb = ieee80211_getmgtframe(&cursor, sizeof(struct net80211_frame), capacity);
    if (eb == NULL)
        return ESP_ERR_NO_MEM;

    memset(eb->desc->buf, 0, capacity);

    body = cursor;
    cursor = body + FTM_FIXED_LEN;
    memset(body, 0, FTM_FIXED_LEN);
    body[0] = IEEE80211_ACTION_CAT_PUBLIC;
    body[1] = IEEE80211_ACTION_PUBLIC_FTM;

    if (session == NULL) {
        uint8_t *ie = cursor;
        struct ieee80211_ftm_params *params = (struct ieee80211_ftm_params *)(ie + 2);
        uint8_t status;
        uint8_t value;

        ie[0] = IEEE80211_ELEMID_FTM_PARAMS;
        ie[1] = IEEE80211_FTM_PARAMS_LEN;
        status = args->status;
        params->status = (uint8_t)((params->status & 0xfcU) | (status & FTM_STATUS_IND_MASK));
        value = status == FTM_STATUS_IND_FAILED ? (uint8_t)(args->status_value & 31U) : 0;
        params->status = (uint8_t)((params->status & 0x83U) | (value << FTM_STATUS_VALUE_SHIFT));
        cursor = ie + FTM_PARAMS_IE_LEN;
    } else {
        uint8_t asap = session->asap;
        uint8_t include_params = args->include_params;
        uint64_t tsf = 0;

        if (asap != 0 || include_params == 0) {
            tx = eb->txdesc;
            tx->flags |= 0x30000000U;
        }

        if (include_params != 0) {
            uint8_t *ie;
            struct ieee80211_ftm_params *params;

            body[2] = session->initial_token;
            ie = cursor;
            params = (struct ieee80211_ftm_params *)(ie + 2);
            ie[0] = IEEE80211_ELEMID_FTM_PARAMS;
            ie[1] = IEEE80211_FTM_PARAMS_LEN;
            params->status = (uint8_t)((params->status & 0x80U) | FTM_STATUS_IND_SUCCESSFUL);
            params->burst = (uint8_t)((session->burst_duration << FTM_BURST_DUR_SHIFT) |
                                      (session->bursts_exp & FTM_BURST_EXP_MASK));
            params->min_delta_ftm = session->min_delta_ftm;

            if (asap != 0) {
                uint8_t old = params->asap;

                params->partial_tsf[0] = 0;
                params->partial_tsf[1] = 0;
                params->asap = (uint8_t)(old | 1U);    /* partial TSF: no preference */
            } else {
                uint64_t start;
                uint32_t partial_tsf;
                uint32_t timeout;

                tsf = hal_get_tsf_time(1);
                start = ftm_resp_get_burst_inst_delay(session, tsf);
                timeout = (uint32_t)((start - tsf) / UINT64_C(1000)) + 500U;
                void (*arm)(void *, uint32_t, bool) = g_osi_funcs_p->_timer_arm;
                partial_tsf = (uint32_t)start >> 10;
                arm(session->session_timer, timeout, 0);

                {
                    uint8_t old = params->asap;

                    params->partial_tsf[0] = (uint8_t)partial_tsf;
                    params->asap = (uint8_t)(old & 0xfeU);
                    params->partial_tsf[1] = (uint8_t)(partial_tsf >> 8);
                }
            }

            {
                uint32_t asap_bit = (uint32_t)session->asap << 2;
                uint32_t per_burst = session->ftms_per_burst;
                uint8_t format_bw = session->format_bw;

                params->asap = (uint8_t)(asap_bit | (per_burst << FTM_PER_BURST_SHIFT) |
                                         FTM_ASAP_CAPABLE | (params->asap & 1U));
                params->format_bw = (uint8_t)((params->format_bw & 3U) |
                                              ((format_bw & 63U) << FTM_FORMAT_BW_SHIFT));
                params->burst_period[0] = (uint8_t)session->burst_period;
                params->burst_period[1] = (uint8_t)(session->burst_period >> 8);
            }
            cursor += FTM_PARAMS_IE_LEN;
        }

        if (args->include_tsf_sync != 0) {
            uint8_t *ie = cursor;
            uint32_t low_tsf;

            if (tsf == 0)
                tsf = hal_get_tsf_time(1);
            low_tsf = (uint32_t)tsf;

            ie[0] = IEEE80211_ELEMID_EXTENSION;
            ie[1] = FTM_SYNC_IE_LEN - 2u;
            ie[2] = IEEE80211_ELEMID_EXT_FTM_SYNC;
            ie[4] = (uint8_t)(low_tsf >> 8);
            ie[5] = (uint8_t)(low_tsf >> 16);
            ie[3] = (uint8_t)low_tsf;
            ie[6] = (uint8_t)(low_tsf >> 24);
            cursor += FTM_SYNC_IE_LEN;
        }
    }

    desc = eb->desc;
    eb->hdr_len = sizeof(struct net80211_frame);
    header = desc->buf;
    body_len = (uint16_t)((uintptr_t)cursor -
                          ((uintptr_t)header + sizeof(struct net80211_frame)));
    eb->len = body_len;

    desc->ctrl |= LLDESC_OWNER;
    desc->ctrl |= LLDESC_EOF;
    desc->ctrl &= ~LLDESC_SOSF;
    desc->ctrl = (desc->ctrl & ~LLDESC_LENGTH_M) |
                 ((((uint32_t)body_len + sizeof(struct net80211_frame)) & LLDESC_SIZE_M)
                  << LLDESC_LENGTH_S);

    tx = eb->txdesc;
    if ((tx->flags & NET80211_TXDESC_PREFIXED) != 0)
        header += 8;

    struct net80211_frame *wh = (struct net80211_frame *)header;
    wh->fc0 = IEEE80211_FC0_TYPE_MGT | IEEE80211_FC0_SUBTYPE_ACTION;
    wh->fc1 = 0;
    session = args->session;
    wh->duration = 0;
    memcpy(wh->addr1, session != NULL ? session->peer : args->peer, 6);
    memcpy(wh->addr2, mac, 6);
    memcpy(wh->addr3, ieee80211_ethbroadcast, 6);

    tx = eb->txdesc;
    flags = tx->flags;
    tx->flags = flags | 0x00004010U;

    if ((flags & 0x20000000U) != 0) {
        session = args->session;
        if (session != NULL)
            use_ht40 = session->use_ht40;
    }

    tx->rate = use_ht40 != 0 ? WIFI_PHY_RATE_MCS0_LGI : WIFI_PHY_RATE_6M;
    ((uint8_t *)&tx->classification)[0] = 7;    /* TID 7 */
    {
        uint32_t word = (tx->control & 0xfffbffffU) | ((use_ht40 & 1U) << 18);

        tx->control = word;
        tx->timestamp = *(volatile const uint32_t *)(uintptr_t)WIFI_MAC_CLOCK_REG;
        tx->control = (word & 0xfff7ffffU) | (ifx << 19);   /* interface bit 19 */
    }

    if ((flags & 0x20000000U) != 0)
        tx->duration = 0x4000U;

    sched = ic_get_default_sched();
    seq = ni->txseqs[IEEE80211_NONQOS_TID];
    tx->sched = sched;
    ni->txseqs[IEEE80211_NONQOS_TID] = (uint16_t)(seq + 1U);
    wh->seq_ctrl = (uint16_t)((uint32_t)seq << 4);

    if (ieee80211_post_hmac_tx(eb) == 0)
        return 0;

    wifi_log(1, 2, 1, "ActTx: Posting to HMAC failed!");
    return ESP_FAIL;
}
