/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/frame.h"
#include "net80211/output.h"

extern void wifi_log(int, int, int, const char *, ...);
extern struct net80211_ebuf *ieee80211_getmgtframe(uint8_t **, uint32_t, uint32_t);
extern const uint8_t *ic_get_addr(uint32_t);
extern void ieee80211_send_setup(void *, void *, uint8_t, uint32_t,
                                 const uint8_t *, const uint8_t *,
                                 const uint8_t *);
extern void ieee80211_set_tx_desc(void *, void *, uint32_t, uint32_t, uint32_t);
extern void ieee80211_set_tx_pti(void *, uint32_t);

#define NULL_DATA_HDR_LEN        sizeof(struct net80211_frame)

void *ieee80211_encap_null_data(uint32_t power_save, uint32_t unused1,
                               uint32_t unused2)
{
    uint8_t *frame_out = NULL;
    struct net80211_vap *vap = net80211_sta_vap();
    struct net80211_node *ni = vap ? vap->bss : NULL;

    (void)unused1;
    (void)unused2;

    if (!ni) {
        if (!g_ic.mesh_enabled)
            wifi_log(1, 64, 2, "tx null, bss is null");
        return NULL;
    }

    if (ni->vap != vap) {
        wifi_log(1, 64, 2, "tx null, bss_conn is null");
        return NULL;
    }

    struct net80211_ebuf *eb = ieee80211_getmgtframe(&frame_out, NULL_DATA_HDR_LEN, 0);
    if (!eb) {
        wifi_log(1, 64, 2, "m f null\n");
        return NULL;
    }

    uint8_t *frame = eb->desc->buf;
    memset(frame, 0, NULL_DATA_HDR_LEN);
    eb->lens = NULL_DATA_HDR_LEN;     /* hdr_len = 24, len = 0 */

    volatile uint32_t *ctrl = &eb->desc->ctrl;
    *ctrl |= LLDESC_OWNER;
    *ctrl |= LLDESC_EOF;
    *ctrl &= ~LLDESC_SOSF;
    *ctrl = (*ctrl & ~LLDESC_LENGTH_M) | (NULL_DATA_HDR_LEN << LLDESC_LENGTH_S);

    const uint8_t *addr = ic_get_addr(0);
    ieee80211_send_setup(ni, eb, IEEE80211_FC0_TYPE_DATA | IEEE80211_FC0_SUBTYPE_NULL,
                         IEEE80211_NONQOS_TID,
                         addr, ni->macaddr, ni->macaddr);
    ieee80211_set_tx_desc(ni, eb, 7, 8, 0);
    ieee80211_set_tx_pti(eb, 9);

    if (power_save)
        frame[offsetof(struct net80211_frame, fc1)] |= IEEE80211_FC1_PWR_MGT;

    /* txdesc cb_mask: the PM sleep- or wake-null done callback */
    eb->ctrl[offsetof(struct net80211_txdesc, cb_mask) / sizeof(uint32_t)] =
        power_save ? NET80211_TX_CB_BIT(NET80211_TX_CB_PM_SLEEP_NULL)
                   : NET80211_TX_CB_BIT(NET80211_TX_CB_PM_WAKE_NULL);
    return eb;
}
