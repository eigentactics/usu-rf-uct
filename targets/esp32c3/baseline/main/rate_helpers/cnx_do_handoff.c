/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "net80211/wpa_funcs.h"

/* Keep the unsized byte views used by the retail-like -Os schedule. */
extern uint8_t cnx_do_handoff_ic_bytes[] __asm__("g_ic");
extern uint8_t cnx_do_handoff_cnx_bytes[] __asm__("g_cnxMgr");
extern uint8_t *cnx_do_handoff_nvs_bytes __asm__("g_wifi_nvs");
#undef NET80211_IC_BYTES
#define NET80211_IC_BYTES cnx_do_handoff_ic_bytes
#undef NET80211_CNX_BYTES
#define NET80211_CNX_BYTES cnx_do_handoff_cnx_bytes

extern void **g_osi_funcs_p;

extern uint8_t ap_no_lr;
extern uint8_t g_in_blacklist_flag;
extern uint8_t g_rssi_threshold_failure;
extern uint8_t g_authmode_threshold_failure;
extern uint8_t g_authmode_incompatible;

extern void *cnx_choose_rc(void);
extern const uint8_t *wifi_sta_get_prof_password(void);
extern void cnx_add_to_blacklist(const uint8_t *);
extern void cnx_remove_rc(void *);
extern void cnx_remove_all_rc(void);
extern void cnx_clear_blacklist(void);
extern void update_ic_params_using_bss_part0(void)
    __asm__("update_ic_params_using_bss.part.0");

extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_event_post(uint32_t, void *, uint32_t);
extern void pm_coex_set_reconnect_policy(void);
extern void pm_on_coex_schm_status_config(uint32_t);
extern void pm_on_coex_schm_process_restart(void);
extern void pm_wake_done(void);

/* The halfword and word fields are naturally aligned on the pinned target. */
typedef uint16_t handoff_u16 __attribute__((__may_alias__));
typedef uint32_t handoff_u32 __attribute__((__may_alias__));

static inline uint16_t load_u16(const uint8_t *p)
{
    return *(const handoff_u16 *)p;
}

static inline uint32_t load_u32(const uint8_t *p)
{
    return *(const handoff_u32 *)p;
}

static inline void store_u16(uint8_t *p, uint16_t value)
{
    *(handoff_u16 *)p = value;
}

static inline void store_u32(uint8_t *p, uint32_t value)
{
    *(handoff_u32 *)p = value;
}

static inline uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load_u32(p);
}

typedef int (*handoff_candidate_fn)(const uint8_t *);
typedef void (*handoff_failure_fn)(uint8_t);
typedef void (*handoff_timer_fn)(void *);
typedef int (*handoff_coex_enabled_fn)(void);

int cnx_do_handoff(void)
{
    int reason = 0;

    store_u32(NET80211_CNX_BYTES + NET80211_CNX_OFFSET(flags),
              load_u32(NET80211_CNX_BYTES + NET80211_CNX_OFFSET(flags)) |
                  NET80211_CNX_F_CONNECTING);
    uint8_t *saved_sta =
        load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif));
    uint8_t *rc = cnx_choose_rc();

    if (load_u32(NET80211_IC_BYTES + NET80211_IC_OFFSET(mesh_enabled)) != 0) {
        if (rc == 0)
            goto no_candidate;

        int mismatch = 0;
        if (wifi_sta_get_prof_password()[0] == 0)
            mismatch =
                rc[offsetof(struct net80211_node, authmode)] != 0;

        if (wifi_sta_get_prof_password()[0] != 0) {
            if (rc[offsetof(struct net80211_node, authmode)] == 0)
                reason = 111;
            else if (mismatch)
                reason = 110;
        } else if (mismatch) {
            reason =
                110 + (rc[offsetof(struct net80211_node, authmode)] == 0);
        }

        if (reason != 0) {
            cnx_add_to_blacklist(
                rc + offsetof(struct net80211_node, macaddr));
            cnx_remove_rc(rc);
            goto disconnect;
        }
    }

    while (rc != 0) {
        const uint8_t *bssid =
            rc + offsetof(struct net80211_node, macaddr);
        wifi_log(1, 5, 4, "ap found, mac=%02x:%02x:%02x:%02x:%02x:%02x",
                 bssid[0], bssid[1], bssid[2], bssid[3], bssid[4], bssid[5]);

        uint8_t mode =
            rc[offsetof(struct net80211_node, sta_security.pairwise_cipher)];
        uint16_t auth = load_u16(
            rc + offsetof(struct net80211_node, sta_security.auth_word));
        NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.sae_seq)] = 0;
        NET80211_IC_BYTES[
            NET80211_IC_OFFSET(sta_security.pairwise_cipher)] = mode;
        rc[offsetof(struct net80211_node, pairwise_cipher)] = mode;
        uint8_t flags =
            rc[offsetof(struct net80211_node, sta_security.group_cipher)];
        store_u16(NET80211_IC_BYTES +
                  NET80211_IC_OFFSET(sta_security.auth_word), auth);
        NET80211_IC_BYTES[
            NET80211_IC_OFFSET(sta_security.group_cipher)] = flags;
        store_u16(NET80211_IC_BYTES +
                  NET80211_IC_OFFSET(sta_security.pmf_config),
                  load_u16(rc +
                           offsetof(struct net80211_node,
                                    sta_security.pmf_config)));
        NET80211_IC_BYTES[NET80211_IC_OFFSET(sae_h2e)] =
            rc[offsetof(struct net80211_node, sae_h2e)];
        NET80211_IC_BYTES[NET80211_IC_OFFSET(sae_pk)] =
            rc[offsetof(struct net80211_node, sae_pk)];
        NET80211_IC_BYTES[
            NET80211_IC_OFFSET(sta_security.mgmt_group_cipher)] =
            rc[offsetof(struct net80211_node,
                        sta_security.mgmt_group_cipher)];

        if (load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif))
                [offsetof(struct net80211_vap, connect_status)] == 3) {
            wifi_log(1, 4, 4, "connect status %d -> %d", 3, 1);
            load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif))
                [offsetof(struct net80211_vap, connect_status)] = 1;
        }

        wifi_log(1, 4, 5, "bssid=%02x:%02x:%02x:%02x:%02x:%02x, LR=%d",
                 bssid[0], bssid[1], bssid[2], bssid[3], bssid[4], bssid[5],
                 rc[offsetof(struct net80211_node, phy_lr)]);
        ap_no_lr =
            (uint8_t)(rc[offsetof(struct net80211_node, phy_lr)] ^ 1u);

        uint8_t *ops = load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(wpa_cb));
        if (ops != 0) {
            handoff_candidate_fn candidate =
                (handoff_candidate_fn)(uintptr_t)load_u32(
                    ops + offsetof(struct wpa_funcs, wpa_sta_connect));
            if (candidate(bssid) == 0)
                return 0;
        }

        cnx_add_to_blacklist(bssid);
        cnx_remove_rc(rc);
        wifi_log(1, 4, 4, "get next bss");
        rc = cnx_choose_rc();
    }

no_candidate:
    cnx_remove_all_rc();
    cnx_clear_blacklist();

disconnect:
    update_ic_params_using_bss_part0();
    wifi_log(1, 4, 4, "connect status %d -> %d",
             load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif))
                 [offsetof(struct net80211_vap, connect_status)],
             3);
    load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif))
        [offsetof(struct net80211_vap, connect_status)] = 3;

    if (reason == 0) {
        if (g_in_blacklist_flag)
            reason = WIFI_REASON_CONNECTION_FAIL;
        else if (g_rssi_threshold_failure)
            reason = WIFI_REASON_NO_AP_FOUND_IN_RSSI_THRESHOLD;
        else if (g_authmode_threshold_failure)
            reason = WIFI_REASON_NO_AP_FOUND_IN_AUTHMODE_THRESHOLD;
        else if (g_authmode_incompatible)
            reason = WIFI_REASON_NO_AP_FOUND_W_COMPATIBLE_SECURITY;
        else
            reason = WIFI_REASON_NO_AP_FOUND;
    }

    uint8_t reason_byte = (uint8_t)reason;
    uint8_t *ops = load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(wpa_cb));
    handoff_failure_fn failure =
        (handoff_failure_fn)(uintptr_t)load_u32(
            ops + offsetof(struct wpa_funcs, wpa_sta_disconnected_cb));
    failure(reason_byte);

    uint8_t *nvs = cnx_do_handoff_nvs_bytes;
    struct wifi_event_sta_disconnected event;
    event.rssi = -128;
    memset(event.bssid, 0, sizeof event.bssid);
    memcpy(event.ssid, nvs + offsetof(struct wifi_nvs, sta_ssid) + 4,
           sizeof event.ssid);
    event.ssid_len =
        (uint8_t)load_u32(nvs + offsetof(struct wifi_nvs, sta_ssid));
    event.reason = reason_byte;
    wifi_log(1, 5, 4, "Send disconnect event, reason=%d", reason);
    wifi_event_post(NET80211_WIFI_EVENT_STA_DISCONNECTED, &event,
                    sizeof event);
    pm_coex_set_reconnect_policy();

    uint8_t state =
        load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif))
            [offsetof(struct net80211_vap, connect_status)];
    if (state == 0) {
        wifi_log(1, 5, 4, "sta status is idle");
        return 0;
    }

    if (state == 2)
        wifi_log(1, 5, 4, "sta status is wrong password");
    wifi_log(1, 4, 4, "disable connect timer");

    void *timer = saved_sta + offsetof(struct net80211_vap, mlme_timer);
    ((handoff_timer_fn)g_osi_funcs_p[228 / 4])(timer);
    ((handoff_timer_fn)g_osi_funcs_p[232 / 4])(timer);
    pm_on_coex_schm_status_config(0);
    if (((handoff_coex_enabled_fn)g_osi_funcs_p[400 / 4])() != 0)
        pm_on_coex_schm_process_restart();
    pm_wake_done();
    return 0;
}
