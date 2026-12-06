/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"

/* Unsized byte aliases preserve the retail -Os instruction schedule. */
extern uint8_t softap_stop_ic[] __asm__("g_ic");
extern uint8_t *softap_stop_nvs __asm__("g_wifi_nvs");
extern const uint8_t *g_osi_funcs_p;
extern uint8_t TmpSTAAPCloseAP;
extern uint8_t beacon_timer[20];

extern void ftm_responder_cleanup(void);
extern void pwrsave_flushq(void *, uint32_t);
extern int ieee80211_send_mgmt(void *, uint32_t, uint32_t);
extern void cnx_node_leave(void *);
extern void ieee80211_empty_txq(uint32_t);
extern void clear_mac_queue(uint32_t);
extern void hal_disable_softap_tsf(void);
extern void ic_disable_crypto(uint32_t, uint32_t);
extern void ic_del_key_all(uint32_t, uint32_t);
extern void clear_ic_key(uint32_t);
extern void ic_set_vif(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
                       uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_event_post(uint32_t, void *, uint32_t);

/* These fields and function slots are naturally aligned in the pinned ABI. */
typedef uint8_t *ap_byte_ptr __attribute__((__may_alias__));
typedef uint32_t ap_u32 __attribute__((__may_alias__));
typedef uint16_t ap_u16 __attribute__((__may_alias__));
typedef void (*ap_callback)(void *) __attribute__((__may_alias__));

#define AP_PTR_AT(base, offset) (*(const ap_byte_ptr *)((base) + (offset)))
#define AP_U32_AT(base, offset) (*(ap_u32 *)((base) + (offset)))
#define AP_U16_AT(base, offset) (*(ap_u16 *)((base) + (offset)))
#define AP_CALLBACK_AT(base, offset) \
    (*(const ap_callback *)((base) + (offset)))

int wifi_softap_stop(void)
{
    uint8_t *ap = AP_PTR_AT(
        softap_stop_ic, offsetof(struct ieee80211com, ap_vif));
    uint8_t saved_mode =
        softap_stop_ic[offsetof(struct ieee80211com, no_11b_rate)];

    if (ap == 0 ||
        (ap[offsetof(struct net80211_vap, started)] &
         NET80211_VAP_AP_STARTED) == 0)
        return 0;

    ftm_responder_cleanup();

    for (uint8_t i = 1;
         i <= softap_stop_nvs[offsetof(struct wifi_nvs, ap_max_conn)]; ++i) {
        unsigned offset =
            i <= NET80211_AP_NODE_SLOTS - 1
                ? offsetof(struct net80211_vap, nodes) + 4u * i
                : offsetof(struct net80211_vap, nodes_ext) -
                      4u * NET80211_AP_NODE_SLOTS + 4u * i;
        uint8_t *node = AP_PTR_AT(ap, offset);

        if (node == 0)
            continue;

        pwrsave_flushq(node, 1);
        ieee80211_send_mgmt(node, 160, 2);
        ieee80211_send_mgmt(node, 192, 2);
        AP_U16_AT(node, offsetof(struct net80211_node, leave_reason)) = 2;
        pwrsave_flushq(node, 0);
        cnx_node_leave(node);
    }

    ieee80211_empty_txq(1);
    clear_mac_queue(0);
    clear_mac_queue(1);
    clear_mac_queue(2);
    clear_mac_queue(3);

    TmpSTAAPCloseAP = 1;
    AP_CALLBACK_AT(g_osi_funcs_p, 228)(beacon_timer);
    AP_CALLBACK_AT(g_osi_funcs_p, 232)(beacon_timer);
    hal_disable_softap_tsf();

    ic_disable_crypto(
        1, softap_stop_ic[offsetof(struct ieee80211com, espnow_init_flag)]);
    ic_del_key_all(
        1, AP_U32_AT(softap_stop_ic,
                     offsetof(struct ieee80211com, mt_key_mask) + 4));
    clear_ic_key(2);
    clear_ic_key(3);
    ic_set_vif(
        1, 1, 0, 1, (saved_mode >> 5) & 1u,
        softap_stop_ic[offsetof(struct ieee80211com, espnow_init_flag)]);

    uint8_t *current_ap = AP_PTR_AT(
        softap_stop_ic, offsetof(struct ieee80211com, ap_vif));
    void *hostap = AP_PTR_AT(
        current_ap, offsetof(struct net80211_vap, hostap_priv));

    AP_U32_AT(current_ap, offsetof(struct net80211_vap, flags)) &=
        ~NET80211_VAP_F_PRIVACY;
    current_ap[offsetof(struct net80211_vap, dot11_authmode)] =
        NET80211_DOT11_AUTH_NONE;
    AP_U32_AT(AP_PTR_AT(current_ap,
                        offsetof(struct net80211_vap, nodes)),
              offsetof(struct net80211_node, flags)) = 0;

    if (hostap != 0) {
        const uint8_t *wpa_funcs = AP_PTR_AT(
            softap_stop_ic, offsetof(struct ieee80211com, wpa_cb));

        if (wpa_funcs == 0) {
            /* The listing does not include the retail format literal. */
            wifi_log(1, 2048, 1, "%s %d\n",
                     "ieee80211_hostap.c", 495);
            for (;;) {
            }
        }

        AP_CALLBACK_AT(wpa_funcs,
                       offsetof(struct wpa_funcs, wpa_ap_deinit))(hostap);
        AP_U32_AT(current_ap,
                  offsetof(struct net80211_vap, hostap_priv)) = 0;
    }

    ap[offsetof(struct net80211_vap, started)] &=
        (uint8_t)~NET80211_VAP_AP_STARTED;
    wifi_event_post(13, 0, 0);
    return 0;
}
