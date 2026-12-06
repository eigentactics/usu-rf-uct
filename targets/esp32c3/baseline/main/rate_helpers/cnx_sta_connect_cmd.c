/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"
#include "net80211/nvs.h"
#include "net80211/scan.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

/* Keep the unsized byte views used by the retail-like -Os schedule. */
extern uint8_t cnx_sta_connect_cmd_ic_bytes[] __asm__("g_ic");
extern uint8_t cnx_sta_connect_cmd_cnx_bytes[] __asm__("g_cnxMgr");
extern uint8_t *cnx_sta_connect_cmd_nvs_bytes __asm__("g_wifi_nvs");
#undef NET80211_IC_BYTES
#define NET80211_IC_BYTES cnx_sta_connect_cmd_ic_bytes
#undef NET80211_CNX_BYTES
#define NET80211_CNX_BYTES cnx_sta_connect_cmd_cnx_bytes

extern void **g_osi_funcs_p;
extern uint8_t g_mesh_is_root;
extern uint8_t g_mesh_self_organized;
extern uint8_t sta_con_timer[20];
extern uint8_t g_in_blacklist_flag;
extern uint8_t g_rssi_threshold_failure;
extern uint8_t g_authmode_threshold_failure;
extern uint8_t g_authmode_incompatible;

extern void wifi_log(int, int, int, const char *, ...);
extern void *cnx_choose_rc(void);
extern void cnx_remove_rc(void *);
extern void cnx_remove_all_rc(void);
extern void _cnx_start_connect_without_scan(void);
extern void cnx_sta_connect_led_timer_cb(void);
extern void cnx_start_handoff_cb(uint32_t, int);
extern void scan_remove_probe_ssid(uint32_t);
extern void scan_remove_bssid(void);
extern void scan_set_desChan(uint8_t);
extern void scan_add_probe_ssid(uint32_t, void *, uint32_t, uint32_t);
extern int ieee80211_regdomain_chan_in_range(uint8_t);
extern uint8_t ieee80211_regdomain_min_chan(uint32_t);
extern uint8_t scan_prefer_chan(void *);
extern void scan_build_chan_list(uint32_t, uint32_t);
extern void scan_cancel(void);
extern void scan_set_pas_duration(uint32_t);
extern void scan_set_act_duration(uint32_t, uint32_t);
extern int scan_start(uint32_t, uint32_t, void *, void *);

/* The original tail call forwards the handoff's RV32 a0 result. */
extern int cnx_do_handoff_result(void) __asm__("cnx_do_handoff");

typedef void (*timer_op_fn)(void *);
typedef void (*timer_setfn_fn)(void *, void *, void *);
typedef void (*timer_arm_fn)(void *, uint32_t, uint32_t);

static uint32_t load_word(const void *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_word(void *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

int cnx_sta_connect_cmd(uint8_t channel)
{
    uint8_t *initial_nvs = cnx_sta_connect_cmd_nvs_bytes;
    uint32_t scan_flags;
    uint8_t *sta;

    NET80211_IC_BYTES[NET80211_IC_OFFSET(scan_flags)] = 0;
    NET80211_IC_BYTES[NET80211_IC_OFFSET(owe_transition_state)] = 0;
    wifi_log(1, 5, 4, "connect chan=%d", (unsigned)channel);

    if (load_word(NET80211_IC_BYTES + NET80211_IC_OFFSET(mesh_enabled)) != 0 &&
        !g_mesh_is_root && g_mesh_self_organized) {
        if (gScanStruct.ss_state & NET80211_SCAN_SS_RUNNING)
            return 0x3011;

        if (load_word(initial_nvs +
                      offsetof(struct wifi_nvs, sta_ssid)) != 0) {
            uint8_t *rc = cnx_choose_rc();
            if (rc != NULL) {
                uint8_t *nvs = cnx_sta_connect_cmd_nvs_bytes;
                if (nvs[offsetof(struct wifi_nvs, bssid_set)] != 0 &&
                    memcmp(nvs + offsetof(struct wifi_nvs, sta_bssid),
                           rc + offsetof(struct net80211_node, macaddr), 6) ==
                        0 &&
                    nvs[offsetof(struct wifi_nvs, sta_chan)] ==
                        rc[offsetof(struct net80211_node, chan)]) {
                    _cnx_start_connect_without_scan();
                    return cnx_do_handoff_result();
                }

                cnx_remove_rc(rc);
                store_word(NET80211_CNX_BYTES +
                           NET80211_CNX_OFFSET(current_bss), 0);
            }
        }
    }

    scan_remove_probe_ssid(1);
    g_in_blacklist_flag = 0;
    g_authmode_incompatible = 0;
    g_authmode_threshold_failure = 0;
    g_rssi_threshold_failure = 0;

    if (NET80211_IC_BYTES[NET80211_IC_OFFSET(connect_led_enabled)] == 1 &&
        cnx_sta_connect_cmd_nvs_bytes[offsetof(struct wifi_nvs, opmode)] ==
            WIFI_MODE_STA) {
        ((timer_op_fn)g_osi_funcs_p[228 / 4])(sta_con_timer);
        ((timer_op_fn)g_osi_funcs_p[232 / 4])(sta_con_timer);
        ((timer_setfn_fn)g_osi_funcs_p[236 / 4])(
            sta_con_timer, (void *)cnx_sta_connect_led_timer_cb, NULL);
        ((timer_arm_fn)g_osi_funcs_p[224 / 4])(sta_con_timer, 50, 1);
    }

    scan_remove_bssid();
    scan_flags = 0x050f;
    if (channel != 0) {
        scan_set_desChan(channel);
        scan_flags = 0x8400;
    }

    if (load_word(NET80211_CNX_BYTES +
                  NET80211_CNX_OFFSET(reserved_0004)) & 1u) {
        scan_flags |= 0xc000;
    } else {
        uint8_t *ssid =
            initial_nvs + offsetof(struct wifi_nvs, sta_ssid) + 4;
        scan_add_probe_ssid(
            0, ssid,
            initial_nvs[offsetof(struct wifi_nvs, sta_ssid)], 1);

        if (!(scan_flags & NET80211_SCAN_T_DES_CHAN)) {
            uint8_t preferred;

            if (ieee80211_regdomain_chan_in_range(
                    cnx_sta_connect_cmd_nvs_bytes[
                        offsetof(struct wifi_nvs, sta_chan)]))
                preferred =
                    cnx_sta_connect_cmd_nvs_bytes[
                        offsetof(struct wifi_nvs, sta_chan)];
            else
                preferred = scan_prefer_chan(ssid);

            if (!ieee80211_regdomain_chan_in_range(preferred) &&
                (load_word(cnx_sta_connect_cmd_nvs_bytes +
                           offsetof(struct wifi_nvs, band_mode)) &
                 1u))
                preferred = ieee80211_regdomain_min_chan(1);

            scan_build_chan_list(0x20000, preferred);
        }
    }

    sta = (uint8_t *)(uintptr_t)load_word(
        NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif));
    wifi_log(1, 4, 4, "connect status %d -> %d",
             (unsigned)sta[offsetof(struct net80211_vap, connect_status)],
             NET80211_CONNECT_STATUS_CONNECTING);
    sta = (uint8_t *)(uintptr_t)load_word(
        NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif));
    sta[offsetof(struct net80211_vap, connect_status)] =
        NET80211_CONNECT_STATUS_CONNECTING;
    store_word(sta + offsetof(struct net80211_vap, flags),
               load_word(sta + offsetof(struct net80211_vap, flags)) &
                   ~UINT32_C(0x40));
    store_word(NET80211_CNX_BYTES + NET80211_CNX_OFFSET(flags),
               load_word(NET80211_CNX_BYTES + NET80211_CNX_OFFSET(flags)) |
                   NET80211_CNX_F_CONNECTING);

    scan_cancel();
    if (load_word(NET80211_IC_BYTES + NET80211_IC_OFFSET(mesh_enabled)) != 0) {
        if (!g_mesh_is_root && g_mesh_self_organized) {
            scan_flags |= NET80211_SCAN_T_PASSIVE;
            scan_set_pas_duration(1500);
        } else {
            scan_set_act_duration(0, 120);
        }
    }

    cnx_remove_all_rc();
    scan_start(scan_flags, 2, (void *)cnx_start_handoff_cb, NULL);
    return 0;
}
