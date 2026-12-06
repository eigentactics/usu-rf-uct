/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "core/wifi_menuconfig.h"

extern uint8_t g_phy_cap_rx_stbc;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

extern int chm_get_current_band(void);
extern int ieee80211_is_40mhz_valid_bw(unsigned);

/* Callbacks registered by address. */
typedef void (*callback_address)(void);

extern void ieee80211_ampdu_timeout(void);
extern void addba_response_txcb(void);
extern void ht_recv_action_ba_delba(void);
extern void ht_recv_action_ba_addba_request(void);
extern void ht_recv_action_ba_addba_response(void);
extern void ht_send_action_ba_addba(void);
extern void ht_send_action_ba_delba(void);
extern void public_recv_action_ht2040_coex(void);

extern void ic_register_tx_cb(callback_address, unsigned, unsigned);
extern void ieee80211_recv_action_register(unsigned, unsigned, callback_address);
extern void ieee80211_send_action_register(unsigned, unsigned, callback_address);

/* g_wifi_menuconfig fields, read as volatile to keep the retail access order. */
#define MENUCONFIG(field) (*(volatile uint32_t *)&g_wifi_menuconfig.field)

/*
 * Per-interface bandwidth bytes in g_ic (sta_phybw or ap_phybw), indexed by
 * band below. A value of 1 means HT20 only.
 */
#define IC_BW_STA offsetof(struct ieee80211com, sta_phybw)
#define IC_BW_AP  offsetof(struct ieee80211com, ap_phybw)

void ieee80211_ht_attach(uint8_t *vap_bytes)
{
    volatile struct net80211_vap *vap =
        (volatile struct net80211_vap *)(void *)vap_bytes;
    volatile struct ieee80211com *ic = &g_ic;

    /* Reorder window from the static rx buffer count, as a max A-MPDU length exponent. */
    uint32_t product = (MENUCONFIG(static_rx_buf_num) - UINT32_C(1))
                     * UINT32_C(3);
    uint8_t window = (uint8_t)((int32_t)product / 2);
    uint16_t window_class = window <= 15 ? 0 :
                            window <= 31 ? 1 :
                            window <= 63 ? 2 : 3;

    if (vap == 0) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_ht.c", 120);
        for (;;) {
        }
    }

    vap->flags_ht = g_phy_cap_rx_stbc == 1
                  ? IEEE80211_FHT_STBC_RX | IEEE80211_FHT_SHORTGI20 | IEEE80211_FHT_HT
                  : IEEE80211_FHT_SHORTGI20 | IEEE80211_FHT_HT;

    int band = chm_get_current_band();
    unsigned bw_offset = (uintptr_t)ic->sta_vif == (uintptr_t)vap ? IC_BW_STA : IC_BW_AP;
    if (band != 1)
        ++bw_offset;

    if (((volatile uint8_t *)ic)[bw_offset] == 1) {
        vap->flags_ht &= ~(IEEE80211_FHT_USEHT40 | IEEE80211_FHT_SHORTGI40);
    } else if (ieee80211_is_40mhz_valid_bw(1) != 0) {
        vap->flags_ht |= IEEE80211_FHT_USEHT40 | IEEE80211_FHT_SHORTGI40;
    }

    uint32_t ampdu_rx = MENUCONFIG(ampdu_rx_enable);
    uint32_t ampdu_tx = MENUCONFIG(ampdu_tx_enable);
    uint32_t amsdu_tx = MENUCONFIG(amsdu_tx_enable);

    if (ampdu_rx != 0) {
        uint32_t caps = vap->flags_ht;
        unsigned iface = (uintptr_t)ic->sta_vif != (uintptr_t)vap;
        vap->flags_ht = caps | IEEE80211_FHT_AMPDU_RX;

        if (ic->ampdu_age_timer_vif_mask == 0) {
            g_osi_funcs_p->_timer_setfn(g_ic.ampdu_age_timer,
                                        (void *)ieee80211_ampdu_timeout, 0);
        }

        ic->ampdu_age_timer_vif_mask |= (uint8_t)(1u << iface);
    }

    if (ampdu_tx != 0)
        vap->flags_ht |= IEEE80211_FHT_AMPDU_TX;
    if (amsdu_tx != 0)
        vap->flags_ht |= IEEE80211_FHT_AMSDU_TX;

    uint32_t caps = vap->flags_ht;
    vap->flags_ht = caps | IEEE80211_FHT_AMSDU_RX;

    uint32_t ht = (caps & IEEE80211_FHT_STBC_RX)
                ? IEEE80211_HTCAP_DSSSCCK40 | IEEE80211_HTCAP_RXSTBC_1STREAM | IEEE80211_HTCAP_SMPS_OFF
                : IEEE80211_HTCAP_DSSSCCK40 | IEEE80211_HTCAP_SMPS_OFF;
    if (caps & IEEE80211_FHT_HT)
        ht |= IEEE80211_HTC_HT;

    vap->htcaps = ht;
    if (caps & (IEEE80211_FHT_AMPDU_TX | IEEE80211_FHT_AMPDU_RX))
        vap->htcaps |= IEEE80211_HTC_AMPDU;
    vap->htcaps |= IEEE80211_HTC_AMSDU;

    /* htextcaps = 0, rx_streams = 1, tx_streams = 1. */
    vap->htext_streams = UINT32_C(0x01010000);
    vap->ampdu_params = window_class;

    ic_register_tx_cb(addba_response_txcb, 13, 1);
    ieee80211_recv_action_register(3, 2, ht_recv_action_ba_delba);
    ieee80211_recv_action_register(3, 0, ht_recv_action_ba_addba_request);
    ieee80211_send_action_register(3, 1, ht_send_action_ba_addba);
    ieee80211_send_action_register(3, 0, ht_send_action_ba_addba);
    ieee80211_recv_action_register(3, 1, ht_recv_action_ba_addba_response);
    ieee80211_send_action_register(3, 2, ht_send_action_ba_delba);
    ieee80211_recv_action_register(4, 0, public_recv_action_ht2040_coex);
}
