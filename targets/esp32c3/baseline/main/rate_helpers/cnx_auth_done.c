/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/cnx.h"
#include "net80211/config.h"
#include "net80211/frame.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "net80211/wpa_funcs.h"

extern uint8_t *cnx_auth_done_nvs_bytes __asm__("g_wifi_nvs");
extern uint8_t *g_misc_nvs;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_init_ps_type;
extern uint8_t g_sta_connected_flag;
extern uint8_t cnx_auth_done_ic_bytes[] __asm__("g_ic");

extern void wifi_log(int, int, int, const char *, ...);
extern uint8_t *sta_get_owe_data(void);
extern int wifi_nvs_set(uint32_t, uint32_t, uint32_t);
extern int wifi_nvs_commit(void);
extern int ieee80211_phy_mode_show(void *, char *);
extern const char *ieee80211_cipher_name(uint8_t);
extern void cnx_remove_rc_except(void *);
extern void cnx_clear_blacklist(void);
extern void pm_on_coex_schm_status_config(uint32_t);
extern void pm_on_coex_schm_process_restart(void);
extern void wifi_station_save_ap_channel(uint8_t);
extern void cnx_sta_pm_part0(uint8_t *) __asm__("cnx_sta_pm.part.0");
extern void pm_wake_done(void);
extern void wifi_event_post(uint32_t, void *, uint32_t);
extern int cnx_start_obss_scan(void);

/* Retain the out-of-line library calls for these fixed-size operations. */
extern void *call_memset(void *, int, size_t) __asm__("memset");
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int call_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*void_ptr_fn)(void *);
typedef int (*int_void_fn)(void);

static inline uint32_t load_word(const void *p)
{
    return *(const alias_u32 *)p;
}

static inline uint8_t *load_ptr(const void *p)
{
    return (uint8_t *)(uintptr_t)load_word(p);
}

static inline uint16_t association_id(const uint8_t *bss)
{
    return *(const alias_u16 *)(bss +
                                offsetof(struct net80211_node, associd)) &
           IEEE80211_AID_MASK;
}

static inline uint32_t mesh_ps_type_word(void)
{
    uint32_t value;

    /* The pinned object loads a full word from this symbol. */
#ifdef __riscv
    __asm__ volatile ("lw %0, 0(%1)"
                      : "=r"(value)
                      : "r"(&g_mesh_init_ps_type)
                      : "memory");
#else
    value = *(const volatile alias_u32 *)(const void *)&g_mesh_init_ps_type;
#endif
    return value;
}

static uint32_t event_authmode(uint8_t mode, uint8_t cipher,
                               const uint8_t *bss)
{
    if (cipher >= NET80211_CIPHER_WEP && cipher <= NET80211_CIPHER_WEP104)
        return WIFI_AUTH_WEP;

    switch (mode) {
    case NET80211_AUTH_NONE:
        return WIFI_AUTH_OPEN;
    case NET80211_AUTH_WPA_PSK:
        return WIFI_AUTH_WPA_PSK;
    case NET80211_AUTH_WPA2_ENT:
    case NET80211_AUTH_WPA2_ENT_SHA256:
        if ((uint8_t)(bss[offsetof(struct net80211_node, authmode)] -
                      WIFI_AUTH_WPA3_ENTERPRISE) <= 1)
            return WIFI_AUTH_WPA3_ENTERPRISE;
        return cipher == NET80211_CIPHER_TKIP
            ? WIFI_AUTH_WPA_ENTERPRISE : WIFI_AUTH_ENTERPRISE;
    case NET80211_AUTH_WPA2_PSK:
    case NET80211_AUTH_WPA2_PSK_SHA256:
    case NET80211_AUTH_WPA2_FT_PSK:
        return cipher == NET80211_CIPHER_TKIP
            ? WIFI_AUTH_WPA_PSK : WIFI_AUTH_WPA2_PSK;
    case NET80211_AUTH_WPA3_PSK:
    case NET80211_AUTH_WPA3_PSK_EXT_KEY:
    case NET80211_AUTH_WPA3_FT_SAE:
        return WIFI_AUTH_WPA3_PSK;
    case NET80211_AUTH_WAPI_PSK:
        return WIFI_AUTH_WAPI_PSK;
    case NET80211_AUTH_WPA2_ENT_SHA384_SUITE_B:
        return WIFI_AUTH_WPA3_ENT_192;
    case NET80211_AUTH_WPA3_OWE:
        return WIFI_AUTH_OWE;
    case NET80211_AUTH_WPA3_DPP:
        return WIFI_AUTH_DPP;
    default:
        return WIFI_AUTH_MAX;
    }
}

/*
 * Security name for the connection log. Mirrors retail cnx_auth_done: WEP
 * ciphers by table, otherwise the internal authmode refined by the
 * BSS node's protocol byte at +651 (2 = WPA, 5 = RSN, 14/15 = Suite-B SHA256,
 * 16 = WPA Enterprise).
 */
static const char *auth_log_name(uint8_t cipher, const uint8_t *rc)
{
    static const char *const wep[] = {"WEP", "WEP-40", "WEP-104"};
    if ((uint8_t)(cipher - NET80211_CIPHER_WEP) <= 2)
        return wep[cipher - NET80211_CIPHER_WEP];
    const uint8_t proto = rc[offsetof(struct net80211_node, authmode)];
    switch (NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.authmode)]) {
    case NET80211_AUTH_NONE:  return "Open Auth";
    case NET80211_AUTH_WPA_PSK:  return "WPA-PSK";
    case NET80211_AUTH_WPA2_ENT:
        if (proto == WIFI_AUTH_WPA_ENTERPRISE)
            return "WPA-ENT";
        if (proto == WIFI_AUTH_ENTERPRISE)
            return "WPA2-ENT";
        /* retail falls through into the SHA256 enterprise selection */
        goto enterprise_sha256;
    case NET80211_AUTH_WPA2_PSK:
        return proto != WIFI_AUTH_WPA_PSK ? "WPA2-PSK" : "WPA-PSK";
    case NET80211_AUTH_WPA2_CCKM:  return "WPA2-CCKM";
    case NET80211_AUTH_WPA2_PSK_SHA256:
        return proto != WIFI_AUTH_WPA_PSK ? "WPA2-PSK-SHA256" : "WPA-PSK-SHA256";
    case NET80211_AUTH_WPA3_PSK:  return "WPA3-SAE";
    case NET80211_AUTH_WPA2_ENT_SHA256:
    enterprise_sha256:
        if ((uint8_t)(proto - WIFI_AUTH_WPA3_ENTERPRISE) <= 1)
            return "WPA3-ENT-SHA256";
        if (proto == WIFI_AUTH_ENTERPRISE)
            return "WPA2-ENT-SHA256";
        return proto != WIFI_AUTH_WPA_ENTERPRISE
            ? "WPA3-ENT-192" : "WPA-ENT-SHA256";
    case NET80211_AUTH_WAPI_PSK: return "WAPI-PSK";
    case NET80211_AUTH_WAPI_CERT: return "WAPI-CERT";
    case NET80211_AUTH_WPA2_ENT_SHA384_SUITE_B: return "WPA3-ENT-192";
    case NET80211_AUTH_WPA2_FT_PSK:
        return proto != WIFI_AUTH_WPA_PSK ? "WPA2-PSK-FT" : "WPA-PSK-FT";
    case NET80211_AUTH_WPA3_OWE: return "WPA3-OWE";
    case NET80211_AUTH_WPA3_PSK_EXT_KEY: return "WPA3-SAE-EXT";
    case NET80211_AUTH_WPA3_DPP: return "WPA3-DPP";
    case NET80211_AUTH_WPA3_FT_SAE: return "WPA3-SAE-FT";
    default: return "Unknown";
    }
}

int cnx_auth_done(void)
{
    uint8_t *nvs = cnx_auth_done_nvs_bytes;
    uint8_t *sta = load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif));
    uint8_t *rc = load_ptr(
        NET80211_CNX_BYTES + NET80211_CNX_OFFSET(current_bss));
    _Alignas(uint32_t) struct wifi_event_sta_connected event;

    call_memset(&event, 0, sizeof event);

    uint8_t *profile = nvs + offsetof(struct wifi_nvs, sta_ssid);
    if (nvs[offsetof(struct wifi_nvs, sta_owe)] != 0) {
        struct wifi_owe_transition_data *owe =
            (struct wifi_owe_transition_data *)(void *)sta_get_owe_data();

        if (cnx_auth_done_nvs_bytes[
                offsetof(struct wifi_nvs, sta_minauth)] == 0 &&
            call_memcmp(owe->open_bssid,
                        load_ptr(sta + offsetof(struct net80211_vap, bss)) +
                            offsetof(struct net80211_node, macaddr),
                        sizeof owe->open_bssid) == 0) {
            struct wifi_owe_transition_data *owe_data =
                (struct wifi_owe_transition_data *)(void *)sta_get_owe_data();
            profile = (uint8_t *)owe;
            if (owe_data != NULL) {
                if (owe_data->open_channel == 0 || owe_data->owe_channel == 0) {
                    wifi_log(1, 4, 4, "Skip NVS write: OWE-only connection (no transition mode)");
                } else if (wifi_nvs_set(WIFI_NVS_ITEM_STA_OWE_DATA,
                                        (uint32_t)(uintptr_t)owe_data,
                                        NET80211_IC_BYTES[
                                            NET80211_IC_OFFSET(storage)] == 0) == 0) {
                    wifi_nvs_commit();
                }
            }
        }
    }

    NET80211_IC_BYTES[NET80211_IC_OFFSET(owe_transition_state)] = 0;
    uint8_t *bss =
        load_ptr(sta + offsetof(struct net80211_vap, bss));
    if (bss == NULL) {
        wifi_log(1, 4, 2, "auth is done, but sta is disconnected");
        return 0;
    }

    if ((load_word(bss + offsetof(struct net80211_node, flags)) &
         NET80211_NODE_F_CONNECTED) == 0) {
        _Alignas(uint32_t) char phy[8];
        char ssid_log[33];
        ieee80211_phy_mode_show(bss, phy);
        uint8_t *ssid = profile + 4;
        ssid_log[32] = '\0';
        call_memcpy(ssid_log, ssid, 32);

        bss = load_ptr(sta + offsetof(struct net80211_vap, bss));
        int aid = association_id(bss);
        int channel = bss[offsetof(struct net80211_node, chan)];
        uint8_t bandwidth =
            bss[offsetof(struct net80211_node, chan) + 1];
        const char *bw_name = bandwidth == WIFI_SECOND_CHAN_NONE ? "BW20" :
                              bandwidth == WIFI_SECOND_CHAN_ABOVE
                                  ? "40U" : "40D";
        wifi_log(1, 4, 3,
                 "connected with %s, aid = %d, channel %d, %s, "
                 "bssid = %02x:%02x:%02x:%02x:%02x:%02x",
                 ssid_log, aid, channel, bw_name,
                 (unsigned)bss[offsetof(struct net80211_node, macaddr) + 0],
                 (unsigned)bss[offsetof(struct net80211_node, macaddr) + 1],
                 (unsigned)bss[offsetof(struct net80211_node, macaddr) + 2],
                 (unsigned)bss[offsetof(struct net80211_node, macaddr) + 3],
                 (unsigned)bss[offsetof(struct net80211_node, macaddr) + 4],
                 (unsigned)bss[offsetof(struct net80211_node, macaddr) + 5]);

        uint8_t cipher = NET80211_IC_BYTES[
            NET80211_IC_OFFSET(sta_security.pairwise_cipher)];
        const char *auth_name = auth_log_name(cipher, rc);
        /* SAE dot11 authmode 6 reports its password-element method. */
        const char *security =
            NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.dot11_authmode)] != 6
                ? "" : NET80211_IC_BYTES[NET80211_IC_OFFSET(sae_h2e)] == 0
                    ? " HUNT_AND_PECK" : " H2E";
        int rssi = (int8_t)rc[offsetof(struct net80211_node, rssi)];
        const char *pairwise = ieee80211_cipher_name(cipher);
        const char *group = ieee80211_cipher_name(NET80211_IC_BYTES[
            NET80211_IC_OFFSET(sta_security.group_cipher)]);
        int pmf = *(const alias_u16 *)(NET80211_IC_BYTES +
                                      NET80211_IC_OFFSET(sta_security.pmf_config));
        wifi_log(1, 4, 3, "security: %s%s, phy: %s, rssi: %d, cipher(pairwise:%s, group:%s), pmf:%d",
                 auth_name, security, phy, rssi, pairwise, group, pmf);

        cnx_remove_rc_except(rc);
        cnx_clear_blacklist();

        uint8_t *misc = g_misc_nvs;
        if (load_word(misc + 4) == 0 || load_word(misc + 8) != 2) {
            ((void_ptr_fn)g_osi_funcs_p[228 / 4])(
                sta + offsetof(struct net80211_vap, mlme_timer));
            ((void_ptr_fn)g_osi_funcs_p[232 / 4])(
                sta + offsetof(struct net80211_vap, mlme_timer));
            pm_on_coex_schm_status_config(0);
            if (((int_void_fn)g_osi_funcs_p[400 / 4])() != 0)
                pm_on_coex_schm_process_restart();
        }

        nvs = cnx_auth_done_nvs_bytes;
        if (nvs[offsetof(struct wifi_nvs, bssid_set)] == 0)
            call_memcpy(
                nvs + offsetof(struct wifi_nvs, sta_bssid),
                load_ptr(sta + offsetof(struct net80211_vap, bss)) +
                    offsetof(struct net80211_node, macaddr),
                sizeof ((struct wifi_nvs *)0)->sta_bssid);

        wifi_station_save_ap_channel(
            load_ptr(sta + offsetof(struct net80211_vap, bss))
                [offsetof(struct net80211_node, chan)]);

        bss = load_ptr(sta + offsetof(struct net80211_vap, bss));
        NET80211_IC_BYTES[NET80211_IC_OFFSET(use_supp_pmk_cache)] = 1;
        uint32_t flags =
            load_word(bss + offsetof(struct net80211_node, flags));
        bss[offsetof(struct net80211_node, security_protocol)] = 0;
        *(alias_u32 *)(bss + offsetof(struct net80211_node, flags)) =
            flags | NET80211_NODE_F_CONNECTED;
        uint32_t mesh_context = load_word(
            NET80211_IC_BYTES + NET80211_IC_OFFSET(mesh_enabled));
        g_sta_connected_flag = 1;

        if (mesh_context == 0 || mesh_ps_type_word() == 0)
            cnx_sta_pm_part0(rc);
        pm_wake_done();

        call_memcpy(event.ssid, ssid, sizeof event.ssid);
        event.ssid_len = (uint8_t)load_word(profile);
        call_memcpy(event.bssid,
                    sta + offsetof(struct net80211_vap, bssid),
                    sizeof event.bssid);

        bss = load_ptr(sta + offsetof(struct net80211_vap, bss));
        cipher = cnx_auth_done_ic_bytes[
            NET80211_IC_OFFSET(sta_security.pairwise_cipher)];
        channel = bss[offsetof(struct net80211_node, chan)];
        uint8_t mode =
            cnx_auth_done_ic_bytes[NET80211_IC_OFFSET(sta_security.authmode)];
        event.channel = (uint8_t)channel;
        *(alias_u32 *)&event.authmode = event_authmode(mode, cipher, bss);

        call_memcpy(bss + offsetof(struct net80211_node, ssid), ssid,
                    sizeof event.ssid);
        *(alias_u16 *)&event.aid = association_id(
            load_ptr(sta + offsetof(struct net80211_vap, bss)));

        uint8_t *callbacks =
            load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(wpa_cb));
        ((void_ptr_fn)(uintptr_t)load_word(
            callbacks +
            offsetof(struct wpa_funcs, wpa_sta_connected_cb)))(
            rc + offsetof(struct net80211_node, macaddr));
        wifi_log(1, 4, 4, "Send sta connected event");
        wifi_event_post(NET80211_WIFI_EVENT_STA_CONNECTED, &event, sizeof event);

        wifi_log(1, 4, 4, "connect status %d -> %d",
                 load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif))
                     [offsetof(struct net80211_vap, connect_status)],
                 NET80211_CONNECT_STATUS_CONNECTED);
        load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif))
            [offsetof(struct net80211_vap, connect_status)] =
                NET80211_CONNECT_STATUS_CONNECTED;
        NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_ip_set)] = 0;
        rc[offsetof(struct net80211_node, bss_retry)] = 0;
    }

    cnx_start_obss_scan();
    return 1;
}
