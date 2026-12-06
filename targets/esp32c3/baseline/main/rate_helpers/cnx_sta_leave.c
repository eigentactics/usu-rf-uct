/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"

/* Keep the unsized byte views used by the retail-like -Os schedule. */
extern uint8_t cnx_sta_leave_ic_bytes[] __asm__("g_ic");
extern uint8_t cnx_sta_leave_cnx_bytes[] __asm__("g_cnxMgr");
extern uint8_t *cnx_sta_leave_nvs_bytes __asm__("g_wifi_nvs");
#undef NET80211_IC_BYTES
#define NET80211_IC_BYTES cnx_sta_leave_ic_bytes
#undef NET80211_CNX_BYTES
#define NET80211_CNX_BYTES cnx_sta_leave_cnx_bytes

extern void **g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern uint8_t g_mesh_is_root;
extern uint8_t g_mesh_self_organized;
extern uint8_t sta_csa_timer[20];
extern uint8_t cnx_csa_timer[20];
extern uint8_t ieee80211_ethbroadcast[6];
extern uint8_t ap_no_lr;
extern uint8_t is_connected_sync;
extern uint8_t g_sta_connected_flag;

extern void ftm_initiator_on_disconnect(void);
extern void ic_set_sta(uint8_t, void *);
/* The original RV32 call to pm_stop explicitly sets a0 to zero. */
extern void pm_stop_rv32(uint32_t) __asm__("pm_stop");
extern void pm_disable_keep_alive_timer(void);
extern void wifi_log(int, int, int, const char *, ...);
extern void ieee80211_ht_node_cleanup(void *);
extern void cnx_rc_update_state_metric(void *, int, int);
extern void cnx_remove_rc(void *);
extern void cnx_remove_from_blacklist(const uint8_t *);
extern void ic_del_key_all(uint32_t, uint32_t);
extern void clear_ic_key(uint8_t);
extern void ieee80211_update_phy_country(void);
extern void ieee80211_update_channel(void *);
extern void wifi_set_rx_policy(uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*void_fn)(void);
typedef void (*ptr_fn)(void *);
typedef void (*address_fn)(const uint8_t *);

static inline uint16_t load16(const uint8_t *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t load32(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static inline void store32(uint8_t *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static inline uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

static inline ptr_fn osi_fn(unsigned byte_offset)
{
    return (ptr_fn)(uintptr_t)g_osi_funcs_p[byte_offset / 4u];
}

static inline void dispose_timer(void *timer)
{
    osi_fn(228)(timer);
    osi_fn(232)(timer);
}

void cnx_sta_leave(uint8_t *iface, uint8_t *bss)
{
    ftm_initiator_on_disconnect();
    if (load16(bss + offsetof(struct net80211_node, associd)) != 0) {
        ic_set_sta(0, bss);
        pm_stop_rv32(0);
        pm_disable_keep_alive_timer();
    }

    wifi_log(1, 4, 4, "stop CSA timer");
    dispose_timer(cnx_csa_timer);
    dispose_timer(sta_csa_timer);
    NET80211_IC_BYTES[NET80211_IC_OFFSET(csa_in_progress)] = 0;
    dispose_timer(bss +
                  offsetof(struct net80211_node, sa_query_retry_timer));
    dispose_timer(bss +
                  offsetof(struct net80211_node, sa_query_timeout_timer));
    dispose_timer(bss + offsetof(struct net80211_node, obss_scan_timer));
    dispose_timer(iface +
                  offsetof(struct net80211_vap, assoc_comeback_timer));

    unsigned auth =
        NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.authmode)];
    if (auth == 4 || auth == 10 || auth == 13) {
        uint8_t *ops = load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(wpa2_cb));
        if (ops != NULL) {
            void_fn cb =
                (void_fn)(uintptr_t)load32(
                    ops + offsetof(struct wpa2_funcs, wpa2_deinit));
            if (cb != NULL)
                cb();
        }
        store32(NET80211_IC_BYTES + NET80211_IC_OFFSET(wpa2_ent_state), 0);
    }

    uint8_t *ops = load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(wapi_cb));
    if (ops != NULL) {
        address_fn cb = (address_fn)(uintptr_t)load32(ops + 16);
        if (cb != NULL)
            cb(ieee80211_ethbroadcast);
    }

    ieee80211_ht_node_cleanup(bss);
    store32(NET80211_CNX_BYTES + NET80211_CNX_OFFSET(flags), 2);
    if ((bss[offsetof(struct net80211_node, reserved_00a)] & 2u) != 0) {
        bss[offsetof(struct net80211_node, reserved_00a)] &= (uint8_t)~2u;
        cnx_rc_update_state_metric(bss, -7, 1);
        store32(NET80211_CNX_BYTES + NET80211_CNX_OFFSET(connect_entry),
                (uint32_t)(uintptr_t)bss);
    }

    is_connected_sync = 0;
    if (!(load32(NET80211_IC_BYTES + NET80211_IC_OFFSET(mesh_enabled)) != 0 &&
          g_mesh_is_root == 0 &&
          g_mesh_self_organized != 0 &&
          cnx_sta_leave_nvs_bytes[offsetof(struct wifi_nvs, bssid_set)] != 0 &&
          memcmp(cnx_sta_leave_nvs_bytes +
                     offsetof(struct wifi_nvs, sta_bssid),
                 bss + offsetof(struct net80211_node, macaddr), 6) == 0)) {
        wifi_log(1, 4, 5, "bss connection retry cnt=%d",
                 (int)bss[offsetof(struct net80211_node, bss_retry)]);

        if (load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif))
                    [offsetof(struct net80211_vap, connect_status)] == 6 ||
            bss[offsetof(struct net80211_node, bss_retry)] == 0) {
            cnx_remove_rc(bss);
        } else {
            --bss[offsetof(struct net80211_node, bss_retry)];
            ops = load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(wpa_cb));
            ((void_fn)(uintptr_t)load32(
                ops + offsetof(struct wpa_funcs,
                               wpa_sta_clear_curr_pmksa)))();
            cnx_remove_from_blacklist(
                bss + offsetof(struct net80211_node, macaddr));
            store32(bss + offsetof(struct net80211_node, flags),
                    load32(bss + offsetof(struct net80211_node, flags)) &
                        ~NET80211_NODE_F_CONNECTED);
        }
        store32(NET80211_CNX_BYTES + NET80211_CNX_OFFSET(current_bss), 0);
    }

    int state =
        load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif))
            [offsetof(struct net80211_vap, connect_status)];
    if (state != 6 ||
        load16(NET80211_IC_BYTES +
               NET80211_IC_OFFSET(sta_security.pmf_config)) == 0) {
        wifi_log(1, 4, 4, "connect status %d -> %d", state, 0);
        load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif))
            [offsetof(struct net80211_vap, connect_status)] = 0;
        ic_del_key_all(0,
                       load32(NET80211_IC_BYTES + NET80211_IC_OFFSET(mt_key_mask)));
        clear_ic_key(4);
        clear_ic_key(0);
        clear_ic_key(1);
    }

    g_sta_connected_flag = 0;
    osi_fn(84)(g_wifi_global_lock);
    ptr_fn unlock = osi_fn(88);
    void *lock = g_wifi_global_lock;
    store32(iface + offsetof(struct net80211_vap, bss), 0);
    unlock(lock);

    ieee80211_update_phy_country();
    ieee80211_update_channel(NULL);
    ap_no_lr = 0;
    wifi_log(1, 12, 4, "filter: set rx policy=%d", 7);
    wifi_set_rx_policy(7);
}
