/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/output.h"
#include "net80211/wifi_defs.h"
#include "pp/esf_buf.h"
#include "pp/pp.h"

extern void *g_wifi_global_lock;

extern int ieee80211_raw_frame_sanity_check(uint32_t, const void *, int, int);
extern struct net80211_ebuf *ic_ebuf_alloc(uint32_t, uint32_t, uint32_t);
extern uint8_t *chm_get_current_channel(void);
extern uint32_t chm_get_band_from_chan(uint8_t);
extern uint32_t ic_get_default_sched(void);
extern uint8_t ic_get_80211_tx_rate(uint8_t);
extern int ieee80211_post_hmac_tx(struct net80211_ebuf *);

/* 802.11 MAC header length of a raw frame passed to esp_wifi_80211_tx(). */
#define RAW_HDR_LEN sizeof(struct net80211_frame)

/* Word index of a net80211_txdesc field in the uint32_t view. */
#define TXW(f) (offsetof(struct net80211_txdesc, f) / sizeof(uint32_t))

/* g_ic.sta_phybw / ap_phybw value for HT40. */
#define PHYBW_HT40 2

int esp_wifi_80211_tx(uint32_t ifx, const void *frame, int len, int en_sys_seq)
{
    int rc = ieee80211_raw_frame_sanity_check(ifx, frame, len, en_sys_seq);
    if (rc != 0)
        return rc;

    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);

    struct net80211_ebuf *eb = ic_ebuf_alloc((uint32_t)(uintptr_t)frame, 1u, (uint32_t)len);
    if (eb == NULL) {
        g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
        return ESP_ERR_NO_MEM;
    }

    uint8_t channel = *chm_get_current_channel();
    (void)chm_get_band_from_chan(channel);

    eb->len = (uint16_t)((uint32_t)len - RAW_HDR_LEN);
    uint32_t *desc = eb->ctrl;
    eb->hdr_len = RAW_HDR_LEN;
    desc[TXW(flags)] |= ESF_TXDESC_RAW;
    uint32_t sched = ic_get_default_sched();
    desc[TXW(sched)] = sched;

    uint8_t rate = ic_get_80211_tx_rate((uint8_t)ifx);
    desc = eb->ctrl;
    ((uint8_t *)desc)[offsetof(struct net80211_txdesc, rate)] = rate;

    /* Tx control word 4: bit 18 = HT40, bit 19 = interface. */
    uint32_t mode_bit = (uint32_t)((ifx == 0 ? g_ic.sta_phybw[0] : g_ic.ap_phybw[0]) == PHYBW_HT40) << 18;
    desc[TXW(control)] = (desc[TXW(control)] & 0xfffbffffu) | mode_bit;

    /* Bit 0: the hardware fills in the sequence number. */
    if (en_sys_seq != 0)
        desc[TXW(flags)] |= 1u;

    desc[TXW(control)] = (desc[TXW(control)] & ~PP_TXDESC_IFX_MASK) | ((ifx & 1u) << 19);
    desc[TXW(cb_mask)] = NET80211_TX_CB_BIT(NET80211_TX_CB_FREEDOM);

    (void)ieee80211_post_hmac_tx(eb);
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
    return rc;
}
