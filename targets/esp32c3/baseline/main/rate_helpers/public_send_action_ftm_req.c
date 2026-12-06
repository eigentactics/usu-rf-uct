/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/action.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ftm.h"
#include "net80211/node.h"
#include "net80211/wifi_defs.h"
#include "pp/mac_regs.h"

extern const uint8_t ieee80211_ethbroadcast[6];

extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern struct net80211_ebuf *ieee80211_getmgtframe(uint8_t **, uint32_t, uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint32_t ic_get_default_sched(void);
extern int ieee80211_post_hmac_tx(struct net80211_ebuf *);

/* Keep the original libc calls rather than expanding them as builtins. */
extern void *ftm_memset(void *, int, size_t) __asm__("memset");
extern void *ftm_memcpy(void *, const void *, size_t) __asm__("memcpy");

#define FTM_REQ_FIXED_LEN 3u   /* category, action, trigger */

/*
 * Build and post an FTM Request (Public Action 32) to the initiator
 * session's responder. request is an FTM_REQ_* mode; only the initial
 * request carries the FTM Parameters element.
 */
int public_send_action_ftm_req(struct net80211_node *ni, uint32_t arg1,
                               uint32_t arg2, uint32_t request)
{
    uint8_t mac[6];
    uint8_t *cursor;

    (void)arg1;
    (void)arg2;

    wifi_get_macaddr(WIFI_IF_STA, mac);
    uint8_t mode = (uint8_t)request;
    cursor = NULL;
    const struct ftm_initiator_session *session = s_ftm_initiator;
    struct net80211_ebuf *eb = ieee80211_getmgtframe(
        &cursor, sizeof(struct net80211_frame),
        sizeof(struct net80211_frame) + FTM_REQ_FIXED_LEN +
            (mode != FTM_REQ_INITIAL ? 0u : 2u + IEEE80211_FTM_PARAMS_LEN));
    if (eb == NULL) {
        wifi_log(1, 64, 1, "Failed to allocate memory for FTM Request frame!");
        return ESP_ERR_NO_MEM;
    }

    ftm_memset(eb->desc->buf, 0, sizeof(struct net80211_frame));

    uint8_t *body = cursor;
    body[0] = IEEE80211_ACTION_CAT_PUBLIC;
    body[1] = IEEE80211_ACTION_PUBLIC_FTM_REQUEST;
    body[2] = (uint8_t)(mode != FTM_REQ_STOP);  /* trigger */
    cursor = body + FTM_REQ_FIXED_LEN;

    if (mode == FTM_REQ_INITIAL) {
        ftm_memset(cursor, 0, 2u + IEEE80211_FTM_PARAMS_LEN);

        struct ieee80211_ftm_params *params =
            (struct ieee80211_ftm_params *)(cursor + 2);
        uint8_t asap = session->asap;
        uint32_t per_burst = session->ftms_per_burst;
        uint32_t exponent = session->bursts_exp;

        cursor[0] = IEEE80211_ELEMID_FTM_PARAMS;
        cursor[1] = IEEE80211_FTM_PARAMS_LEN;
        params->burst = (uint8_t)((params->burst & 0xf0u) | (exponent & FTM_BURST_EXP_MASK));
        params->asap = (uint8_t)((params->asap & 3u) |
                                 ((uint32_t)asap << 2) |
                                 (per_burst << FTM_PER_BURST_SHIFT));

        uint32_t duration = session->burst_duration;
        if (duration == 0)
            duration = 9;
        params->burst = (uint8_t)((params->burst & FTM_BURST_EXP_MASK) |
                                  (duration << FTM_BURST_DUR_SHIFT));
        params->format_bw = (uint8_t)((params->format_bw & 3u) |
                                      ((session->use_ht40 ? FTM_FORMAT_HT_MIXED_40
                                                          : FTM_FORMAT_HT_MIXED_20)
                                       << FTM_FORMAT_BW_SHIFT));

        uint16_t period = (uint16_t)session->burst_period;
        params->burst_period[0] = (uint8_t)period;
        params->burst_period[1] = (uint8_t)(period >> 8);
        params->asap |= 1u;      /* partial TSF timer: no preference */
        cursor += 2u + IEEE80211_FTM_PARAMS_LEN;
    }

    struct net80211_lldesc *desc = eb->desc;
    eb->hdr_len = sizeof(struct net80211_frame);
    uint8_t *header = desc->buf;
    uint16_t body_len = (uint16_t)((uintptr_t)cursor -
                                   ((uintptr_t)header + sizeof(struct net80211_frame)));
    eb->len = body_len;

    desc->ctrl |= LLDESC_OWNER;
    desc->ctrl |= LLDESC_EOF;
    desc->ctrl &= ~LLDESC_SOSF;
    uint32_t packed_len = (((uint32_t)body_len + sizeof(struct net80211_frame)) &
                           LLDESC_SIZE_M) << LLDESC_LENGTH_S;
    desc->ctrl = (desc->ctrl & ~LLDESC_LENGTH_M) | packed_len;

    if (eb->txdesc->flags & NET80211_TXDESC_PREFIXED)
        header += 8;

    struct net80211_frame *wh = (struct net80211_frame *)header;
    const uint8_t *peer = s_ftm_initiator->peer;
    wh->fc0 = IEEE80211_FC0_TYPE_MGT | IEEE80211_FC0_SUBTYPE_ACTION;
    wh->fc1 = 0;
    wh->duration = 0;
    ftm_memcpy(wh->addr1, peer, 6);
    ftm_memcpy(wh->addr2, mac, 6);
    ftm_memcpy(wh->addr3, ieee80211_ethbroadcast, 6);

    struct net80211_txdesc *tx = eb->txdesc;
    tx->flags |= 0x00004010u;
    ((uint8_t *)&tx->classification)[0] = 7;    /* TID 7 */
    tx->timestamp = *(const volatile uint32_t *)(uintptr_t)WIFI_MAC_CLOCK_REG;
    tx->control &= 0xfff7ffffu;    /* interface bit 19: STA */
    tx->duration = 0x8000u;

    uint32_t sched = ic_get_default_sched();
    struct net80211_txdesc *current_tx = eb->txdesc;
    tx->sched = sched;
    current_tx->rate = WIFI_PHY_RATE_6M;

    uint16_t seq = ni->txseqs[IEEE80211_NONQOS_TID];
    ni->txseqs[IEEE80211_NONQOS_TID] = (uint16_t)(seq + 1u);
    wh->seq_ctrl = (uint16_t)((uint32_t)seq << 4);

    if (ieee80211_post_hmac_tx(eb) == 0)
        return 0;

    wifi_log(1, 2, 1, "ActTx: Posting to HMAC failed!");
    return ESP_FAIL;
}
