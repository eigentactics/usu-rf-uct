/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "core/misc_nvs.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/input.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"
#include "net80211/wifi_defs.h"

/* Unsized byte views preserve the retail-like -Os instruction schedule. */
extern uint8_t *scan_profile_nvs_bytes __asm__("g_wifi_nvs");
extern uint8_t *scan_profile_misc_bytes __asm__("g_misc_nvs");
extern void **scan_profile_osi_slots __asm__("g_osi_funcs_p");

extern uint8_t g_authmode_incompatible;
extern uint8_t g_authmode_threshold_failure;
extern uint8_t g_rssi_threshold_failure;
extern uint8_t g_in_blacklist_flag;
extern uint8_t g_in_blacklist_scanned_again;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint8_t *sta_get_owe_data(void);
extern int scan_parse_owe_opclass_chan(const uint8_t *, uint8_t *, uint8_t *);
extern void scan_add_owe_channel(uint8_t);
extern int scan_check_hidden(const uint8_t *);
extern void scan_reset_cipher_and_akm(void);
extern int ieee80211_parse_rsn(struct net80211_scan_profile *, const uint8_t *);
extern int ieee80211_parse_wpa(struct net80211_scan_profile *);
extern int ieee80211_parse_wapi(uint8_t *);
extern const char *ieee80211_cipher_name(uint32_t);
extern const char *wifi_sta_get_prof_password(void);
extern int8_t cnx_get_authtype_strength(uint32_t);
extern int cnx_check_bssid_in_blacklist(const uint8_t *);

typedef int (*rsn_ext_parser)(const uint8_t *, uint32_t, uint8_t *);
typedef uint8_t *(*wep_key_parser)(const char *, uint32_t *);
typedef void (*osi_free_fn)(void *);

#define PROFILE_ADDR(profile, member) \
    ((profile) + NET80211_PROFILE_OFFSET(member))
#define NVS_ADDR(nvs, member) \
    ((nvs) + offsetof(struct wifi_nvs, member))
#define MISC_ADDR(nvs, member) \
    ((nvs) + offsetof(struct misc_nvs, member))
#define VAP_ADDR(vap, member) \
    ((vap) + offsetof(struct net80211_vap, member))
#define FRAME_ADDR(frame, member) \
    ((frame) + offsetof(struct net80211_frame, member))
#define WPA_ADDR(table, member) \
    ((table) + offsetof(struct wpa_funcs, member))

static inline uint16_t load16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static inline uint32_t load32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static inline void store32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
}

static inline uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

static inline rsn_ext_parser get_rsn_ext_parser(void)
{
    const uint8_t *table =
        load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(wpa_cb));
    return table ? (rsn_ext_parser)(uintptr_t)load32(
                       WPA_ADDR(table, wpa_parse_wpa_ie)) : 0;
}

static inline wep_key_parser get_wep_key_parser(void)
{
    const uint8_t *table =
        load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(wpa_cb));
    return table ? (wep_key_parser)(uintptr_t)load32(
                       WPA_ADDR(table, wpa_config_parse_string)) : 0;
}

static inline void release_wep_key(void *key)
{
    ((osi_free_fn)scan_profile_osi_slots[
        offsetof(struct wifi_osi_funcs, _free) / sizeof(void *)])(key);
}

static inline void set_privacy_flag(int enabled)
{
    uint8_t *iface =
        load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif));
    uint32_t flags = load32(VAP_ADDR(iface, flags));
    store32(VAP_ADDR(iface, flags),
            enabled ? flags | NET80211_VAP_F_PRIVACY
                    : flags & ~NET80211_VAP_F_PRIVACY);
}

static inline int parse_rsn_and_update_flag(uint8_t *profile,
                                            const uint8_t *ie)
{
    int result = ieee80211_parse_rsn(
        (struct net80211_scan_profile *)(void *)profile, ie);
    g_authmode_incompatible =
        profile[NET80211_PROFILE_OFFSET(incompatible)];
    return result;
}

static inline int misc_has_config(void)
{
    const uint8_t *misc = scan_profile_misc_bytes;
    if (load32(MISC_ADDR(misc, wps_type)) == 0)
        return 0;
    uint32_t mode = load32(MISC_ADDR(misc, wps_status));
    return mode != 0 && mode != 3;
}

#define MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

int scan_profile_check(const uint8_t *frame, uint8_t *profile,
                       uint32_t unused, uint32_t skip_bssid_check)
{
    uint8_t *nvs = scan_profile_nvs_bytes;
    _Alignas(4) uint8_t rsn_ext[36];

    (void)unused;
    memset(rsn_ext, 0, sizeof rsn_ext);

    unsigned reject_wpa = *NVS_ADDR(nvs, sta_pmf_r) ? 1u :
        NET80211_IC_BYTES[NET80211_IC_OFFSET(transition_disable[1])];
    if (NET80211_IC_BYTES[24] == 2)
        return 1;

    if (*NVS_ADDR(nvs, sta_owe)) {
        const struct wifi_owe_transition_data *owe =
            (const struct wifi_owe_transition_data *)(const void *)sta_get_owe_data();
        if (NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_owe_trans_disabled)] &&
            !(load16(PROFILE_ADDR(profile, capinfo)) &
              IEEE80211_CAPINFO_PRIVACY) &&
            !load32(PROFILE_ADDR(profile, owe_transition_ie))) {
            wifi_log(1, 8, 4, "OWE transition is disabled, reject legacy open bss profile");
            goto threshold_failure;
        }

        int32_t owe_len = (int32_t)load32(
            (const uint8_t *)&owe->owe_ssid_len);
        if (owe_len > 0) {
            const uint8_t *current_nvs = scan_profile_nvs_bytes;
            if ((uint32_t)owe_len == load32(NVS_ADDR(current_nvs, sta_ssid)) &&
                memcmp(NVS_ADDR(current_nvs, sta_ssid) + sizeof(uint32_t),
                       owe->owe_ssid, (size_t)owe_len) == 0) {
                wifi_log(1, 8, 1, "Error : SSID of open and owe bss are same");
                return 0;
            }
        }

        uint8_t opclass = 0;
        uint8_t channel = 0;
        if (scan_parse_owe_opclass_chan(
                                        load_ptr(PROFILE_ADDR(
                                            profile, owe_transition_ie)),
                                        &opclass, &channel))
            scan_add_owe_channel(channel);
    }

    const uint8_t *ssid = load_ptr(PROFILE_ADDR(profile, ssid_ie));
    if (!scan_check_hidden(ssid)) {
        uint32_t len = load32(NVS_ADDR(nvs, sta_ssid));
        if (len != ssid[1] ||
            memcmp(NVS_ADDR(nvs, sta_ssid) + sizeof(uint32_t),
                   ssid + 2, len) != 0)
            return 0;
    }

    nvs = scan_profile_nvs_bytes;
    if (*NVS_ADDR(nvs, bssid_set) && !skip_bssid_check &&
        memcmp(NVS_ADDR(nvs, sta_bssid), FRAME_ADDR(frame, addr3),
               sizeof ((struct wifi_nvs *)0)->sta_bssid) != 0)
        return 0;

    uint16_t capability = load16(PROFILE_ADDR(profile, capinfo));
    if (capability & IEEE80211_CAPINFO_IBSS)
        goto incompatible;

    uint8_t *iface =
        load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif));
    if (*VAP_ADDR(iface, connect_status) ==
        NET80211_CONNECT_STATUS_CONNECTED)
        return 1;

    uint32_t state = load32(VAP_ADDR(iface, state));
    if (state - NET80211_S_AUTH <= NET80211_S_ASSOC - NET80211_S_AUTH ||
        state == NET80211_S_RUN)
        return 0;

    profile[NET80211_PROFILE_OFFSET(authmode)] = WIFI_AUTH_OPEN;
    if (load32(PROFILE_ADDR(profile, rsn_ie)) ||
        load32(PROFILE_ADDR(profile, wpa_ie)) ||
        load32(PROFILE_ADDR(profile, rsn_override_ie))) {
        int alt_ok = 0;
        int rsn_ok = 0;
        const uint8_t *ie;

        scan_reset_cipher_and_akm();
        iface = load_ptr(NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif));
        profile[NET80211_PROFILE_OFFSET(authmode)] = WIFI_AUTH_ENTERPRISE;
        uint32_t flags = load32(VAP_ADDR(iface, flags)) &
                         ~NET80211_VAP_F_PRIVACY;
        ie = load_ptr(PROFILE_ADDR(profile, rsn_override_ie));
        store32(VAP_ADDR(iface, flags), flags);

        if (ie) {
            const uint8_t *current_nvs = scan_profile_nvs_bytes;
            if (!*NVS_ADDR(current_nvs, sta_wpa3_com_d) &&
                *NVS_ADDR(current_nvs, sta_pmf_e)) {
                store32(VAP_ADDR(iface, flags),
                        flags | NET80211_VAP_F_PRIVACY);
                alt_ok = parse_rsn_and_update_flag(profile, ie);
                if (alt_ok) {
                    const char *group = ieee80211_cipher_name(
                        NET80211_IC_BYTES[
                            NET80211_IC_OFFSET(sta_security.group_cipher)]);
                    const char *pairwise = ieee80211_cipher_name(
                        NET80211_IC_BYTES[
                            NET80211_IC_OFFSET(sta_security.pairwise_cipher)]);
                    wifi_log(1, 8, 4,
                             "rsn override valid: gcipher=%s ucipher=%s akm=%d mac=%02x:%02x:%02x:%02x:%02x:%02x",
                             group, pairwise,
                             (unsigned)NET80211_IC_BYTES[
                                 NET80211_IC_OFFSET(sta_security.authmode)],
                             MAC_ARGS(FRAME_ADDR(frame, addr2)));

                    ie = load_ptr(PROFILE_ADDR(profile, rsn_override_2_ie));
                    if (!ie) {
                        alt_ok = 0;
                    } else {
                        rsn_ext_parser parse_ext = get_rsn_ext_parser();
                        if (!parse_ext) {
                            wifi_log(1, 8, 1, "null wpa_parse_wpa_ie");
                        } else if (parse_ext(ie, (uint32_t)ie[1] + 2u,
                                             rsn_ext)) {
                            wifi_log(1, 4, 4, "RSNXE parsing failed");
                            alt_ok = 0;
                        }
                    }
                }
            }
        }

        ie = load_ptr(PROFILE_ADDR(profile, rsn_ie));
        if (ie && !alt_ok) {
            set_privacy_flag(1);
            rsn_ok = parse_rsn_and_update_flag(profile, ie);
            if (rsn_ok) {
                const char *group = ieee80211_cipher_name(
                    NET80211_IC_BYTES[
                        NET80211_IC_OFFSET(sta_security.group_cipher)]);
                const char *pairwise = ieee80211_cipher_name(
                    NET80211_IC_BYTES[
                        NET80211_IC_OFFSET(sta_security.pairwise_cipher)]);
                wifi_log(1, 8, 4,
                         "rsn valid: gcipher=%s ucipher=%s akm=%d mac=%02x:%02x:%02x:%02x:%02x:%02x",
                         group, pairwise,
                         (unsigned)NET80211_IC_BYTES[
                             NET80211_IC_OFFSET(sta_security.authmode)],
                         MAC_ARGS(FRAME_ADDR(frame, addr2)));
            }
        }

        ie = load_ptr(PROFILE_ADDR(profile, rsnxe_ie));
        if (ie && rsn_ok) {
            rsn_ext_parser parse_ext = get_rsn_ext_parser();
            if (!parse_ext) {
                wifi_log(1, 8, 1, "null wpa_parse_wpa_ie");
            } else if (parse_ext(ie, (uint32_t)ie[1] + 2u, rsn_ext)) {
                wifi_log(1, 4, 4, "RSNXE parsing failed");
                goto incompatible;
            }
        }

        uint32_t has_wpa = load32(PROFILE_ADDR(profile, wpa_ie));
        if (has_wpa && !reject_wpa &&
            !*NVS_ADDR(scan_profile_nvs_bytes, sta_mbo_e)) {
            if (!alt_ok) {
                if (rsn_ok) {
                    if (ieee80211_parse_wpa(
                            (struct net80211_scan_profile *)(void *)profile)) {
                        scan_reset_cipher_and_akm();
                        parse_rsn_and_update_flag(
                            profile, load_ptr(PROFILE_ADDR(profile, rsn_ie)));
                        if (profile[NET80211_PROFILE_OFFSET(authmode)] !=
                                WIFI_AUTH_WPA2_WPA3_PSK &&
                            !load32(NET80211_IC_BYTES +
                                    NET80211_IC_OFFSET(wpa2_cb)))
                            profile[NET80211_PROFILE_OFFSET(authmode)] =
                                NET80211_IC_BYTES[NET80211_IC_OFFSET(
                                    sta_security.pairwise_cipher)] ==
                                        NET80211_CIPHER_TKIP
                                    ? WIFI_AUTH_WPA_PSK
                                    : WIFI_AUTH_WPA_WPA2_PSK;
                    }
                } else {
                    scan_reset_cipher_and_akm();
                    set_privacy_flag(1);
                    if (!ieee80211_parse_wpa(
                            (struct net80211_scan_profile *)(void *)profile)) {
                        g_authmode_incompatible =
                            profile[NET80211_PROFILE_OFFSET(incompatible)];
                        const char *group = ieee80211_cipher_name(
                            NET80211_IC_BYTES[NET80211_IC_OFFSET(
                                sta_security.group_cipher)]);
                        const char *pairwise = ieee80211_cipher_name(
                            NET80211_IC_BYTES[NET80211_IC_OFFSET(
                                sta_security.pairwise_cipher)]);
                        wifi_log(1, 8, 4,
                                 "wpa invalid: gcipher=%s ucipher=%s akm=%d mac=%02x:%02x:%02x:%02x:%02x:%02x",
                                 group, pairwise,
                                 (unsigned)NET80211_IC_BYTES[
                                     NET80211_IC_OFFSET(sta_security.authmode)],
                                 MAC_ARGS(FRAME_ADDR(frame, addr2)));
                        return 0;
                    }
                    g_authmode_incompatible =
                        profile[NET80211_PROFILE_OFFSET(incompatible)];
                }
            }
        } else if (!alt_ok && !rsn_ok) {
            if (!has_wpa || !reject_wpa)
                return 0;
            wifi_log(1, 8, 4, "WPA AP beacon recieved but sta has set PMF required configuration");
            goto incompatible;
        }
    } else if (load32(PROFILE_ADDR(profile, wapi_ie))) {
        scan_reset_cipher_and_akm();
        ieee80211_parse_wapi(profile);
        set_privacy_flag(1);
    } else if (capability & IEEE80211_CAPINFO_PRIVACY) {
        const char *password = (const char *)NVS_ADDR(nvs, sta_pswd);
        uint32_t key_len = (uint32_t)strlen(password);
        wep_key_parser parse_key = get_wep_key_parser();
        if (!parse_key) {
            wifi_log(1, 8, 1, "wpa_config_parse_string is null");
            goto incompatible;
        }

        uint8_t *key = parse_key(password, &key_len);
        if (!key) {
            wifi_log(1, 8, 2, "WEP key pasrsing failed%s",
                     (const char *)NVS_ADDR(scan_profile_nvs_bytes, sta_pswd));
            goto incompatible;
        }

        uint32_t masked_len = key_len & ~8u;
        if (masked_len != 5) {
            wifi_log(1, 8, 4, "Invalid WEP key %s",
                     (const char *)NVS_ADDR(scan_profile_nvs_bytes, sta_pswd));
            release_wep_key(key);
            goto incompatible;
        }

        scan_reset_cipher_and_akm();
        uint32_t len = key_len;
        if (len == masked_len)
            NET80211_IC_BYTES[
                NET80211_IC_OFFSET(sta_security.pairwise_cipher)] =
                    NET80211_CIPHER_WEP40;
        else if (len == 13)
            NET80211_IC_BYTES[
                NET80211_IC_OFFSET(sta_security.pairwise_cipher)] =
                    NET80211_CIPHER_WEP104;

        uint8_t *wep_key = NET80211_IC_BYTES +
                           NET80211_IC_OFFSET(sta_wep_key);
        store32(wep_key + 0, 0);
        store32(wep_key + 4, 0);
        store32(wep_key + 8, 0);
        store32(wep_key + 12, 0);
        memcpy(wep_key, key, len);
        release_wep_key(key);
        set_privacy_flag(1);
        profile[NET80211_PROFILE_OFFSET(authmode)] = WIFI_AUTH_WEP;
    } else {
        scan_reset_cipher_and_akm();
        set_privacy_flag(0);
        profile[NET80211_PROFILE_OFFSET(authmode)] = WIFI_AUTH_OPEN;
    }

    const uint8_t *rates = load_ptr(PROFILE_ADDR(profile, xrates_ie));
    if (rates) {
        unsigned end = (unsigned)rates[1] + 2u;
        nvs = scan_profile_nvs_bytes;
        for (unsigned i = 2; i < end; ++i) {
            if ((rates[i] & 127u) == 123u &&
                !*NVS_ADDR(nvs, sta_sae_h2e) &&
                profile[NET80211_PROFILE_OFFSET(authmode)] ==
                    WIFI_AUTH_WPA3_PSK) {
                wifi_log(1, 4, 1, "Station SAE H2E disabled, which is required by AP");
                goto incompatible;
            }
        }
    }

    if (load32(PROFILE_ADDR(profile, rsnxe_ie)) ||
        load32(PROFILE_ADDR(profile, rsn_override_2_ie))) {
        if (!get_rsn_ext_parser()) {
            wifi_log(1, 8, 1, "null wpa_parse_wpa_ie");
        } else {
            nvs = scan_profile_nvs_bytes;
            if (*NVS_ADDR(nvs, sta_sae_h2e) != 0 &&
                *NVS_ADDR(nvs, sta_sae_h2e) != 3 && (rsn_ext[32] & 32u))
                NET80211_IC_BYTES[NET80211_IC_OFFSET(sae_h2e)] = 1;
            if (*NVS_ADDR(nvs, sta_sae_pk_mode) != 2 && (rsn_ext[32] & 64u))
                NET80211_IC_BYTES[NET80211_IC_OFFSET(sae_pk)] = 1;
        }
    }

    nvs = scan_profile_nvs_bytes;
    if ((*NVS_ADDR(nvs, sta_sae_pk_mode) == 1 ||
         NET80211_IC_BYTES[NET80211_IC_OFFSET(transition_disable[0])]) &&
        !NET80211_IC_BYTES[NET80211_IC_OFFSET(sae_pk)]) {
        wifi_log(1, 4, 3, "SAE-PK is mandatory but AP does not support it");
        goto incompatible;
    }

    unsigned policy = *NVS_ADDR(nvs, sta_sae_h2e);
    if (policy == 1 && !NET80211_IC_BYTES[NET80211_IC_OFFSET(sae_h2e)]) {
        wifi_log(1, 4, 3, "SAE H2E is configured as mandatory but AP does not support it");
        goto incompatible;
    }

    if (NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.authmode)] ==
        NET80211_AUTH_WPA3_PSK_EXT_KEY) {
        unsigned ext_bit = rsn_ext[32] & 32u;
        unsigned policy_index = (uint8_t)(policy - 1u);
        if (!ext_bit || policy_index > 1u) {
            uint32_t akm_bits = load32(PROFILE_ADDR(profile, akm));
            unsigned auth = profile[NET80211_PROFILE_OFFSET(authmode)];
            const char *status = ext_bit ? "STA" : "AP";

            if (akm_bits & 512u) {
                if (auth == WIFI_AUTH_WPA3_PSK ||
                    auth == WIFI_AUTH_WPA2_WPA3_PSK) {
                    wifi_log(1, 4, 3, "%s does not have H2E enabled. Using SAE to connect", status);
                    NET80211_IC_BYTES[
                        NET80211_IC_OFFSET(sta_security.authmode)] =
                            NET80211_AUTH_WPA3_PSK;
                } else {
                    goto no_compatible_akm;
                }
            } else if (auth == WIFI_AUTH_WPA2_WPA3_PSK) {
                if (akm_bits & 256u) {
                    wifi_log(1, 4, 3, "%s does not have H2E enabled. Using WPA2-PSK-SHA256 to connect", status);
                    NET80211_IC_BYTES[
                        NET80211_IC_OFFSET(sta_security.authmode)] =
                            NET80211_AUTH_WPA2_PSK_SHA256;
                } else {
                    wifi_log(1, 4, 3, "%s does not have H2E enabled. Using WPA2-PSK to connect", status);
                    NET80211_IC_BYTES[
                        NET80211_IC_OFFSET(sta_security.authmode)] =
                            NET80211_AUTH_WPA2_PSK;
                }
            } else {
no_compatible_akm:
                wifi_log(1, 4, 1, "AP's AKM suite is 'SAE Extended Key' but %s does not have H2E enabled", status);
                if (ext_bit && policy_index > 1u)
                    goto incompatible;
                return 0;
            }
        }
    }

    if (profile[NET80211_PROFILE_OFFSET(authmode)] == WIFI_AUTH_OWE) {
        nvs = scan_profile_nvs_bytes;
        if (*NVS_ADDR(nvs, sta_minauth) == WIFI_AUTH_OWE &&
            !*NVS_ADDR(nvs, sta_owe)) {
            wifi_log(1, 4, 4, "Authmode is bad");
            goto incompatible;
        }
        if (*wifi_sta_get_prof_password()) {
            wifi_log(1, 8, 4, "Rejecting OWE beacon - password configured but OWE doesn't use passwords");
            goto incompatible;
        }
    }

    if (!*wifi_sta_get_prof_password() && !misc_has_config() &&
        !load32(NET80211_IC_BYTES + NET80211_IC_OFFSET(wpa2_cb)) &&
        !NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_dpp_configured)]) {
        unsigned auth = profile[NET80211_PROFILE_OFFSET(authmode)];
        if (auth && (auth & 251u) != 9u) {
            wifi_log(1, 4, 4, "receive encrypted ap, but password is empty and no DPP credentials");
            goto incompatible;
        }
    }

    if (NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.authmode)] ==
            NET80211_AUTH_WPA3_OWE &&
        *wifi_sta_get_prof_password()) {
        wifi_log(1, 8, 4, "Ignoring OWE beacon, password is notempty.");
        return 0;
    }

    if (profile[NET80211_PROFILE_OFFSET(authmode)] == WIFI_AUTH_DPP &&
        !NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_dpp_configured)]) {
        wifi_log(1, 4, 4, "DPP AP but DPP credentials not configured");
        goto incompatible;
    }

    int has_password = *wifi_sta_get_prof_password() != '\0';
    unsigned auth = profile[NET80211_PROFILE_OFFSET(authmode)];
    if (!has_password && !misc_has_config()) {
        if (load32(NET80211_IC_BYTES + NET80211_IC_OFFSET(wpa2_cb))) {
            goto check_enterprise_auth;
        }
        if (NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_dpp_configured)] &&
            ((auth >= WIFI_AUTH_WPA_PSK &&
              auth <= WIFI_AUTH_WPA_WPA2_PSK) ||
             auth == WIFI_AUTH_WPA3_PSK ||
             auth == WIFI_AUTH_WPA2_WPA3_PSK)) {
            wifi_log(1, 4, 4, "PSK AP requires password, but only DPP credentials configured");
            goto incompatible;
        }
    } else if (load32(NET80211_IC_BYTES + NET80211_IC_OFFSET(wpa2_cb))) {
check_enterprise_auth:
        if (auth != WIFI_AUTH_ENTERPRISE &&
            auth != WIFI_AUTH_WPA3_ENT_192 &&
            auth != WIFI_AUTH_WPA3_ENTERPRISE &&
            auth != WIFI_AUTH_WPA2_WPA3_ENTERPRISE &&
            auth != WIFI_AUTH_WPA_ENTERPRISE) {
            wifi_log(1, 4, 4, "Enterprise mode enabled, but AP is open/PSK");
            goto incompatible;
        }
    }

    nvs = scan_profile_nvs_bytes;
    unsigned threshold = *NVS_ADDR(nvs, sta_minauth);
    if (auth <= WIFI_AUTH_UNKNOWN) {
        int strength = cnx_get_authtype_strength(auth);
        int minimum = cnx_get_authtype_strength(threshold);
        if (strength >= minimum)
            goto check_rssi;
    }
    wifi_log(1, 4, 2, "authmode threshold failure, ignore!, (recvd, thresh) : (%d, %d)",
             auth, threshold);
    goto threshold_failure;

check_rssi:
    {
        int32_t rssi = (int32_t)load32(PROFILE_ADDR(profile, rssi));
        int minimum_rssi = (int8_t)*NVS_ADDR(nvs, sta_minrssi);
        if (rssi < minimum_rssi) {
            wifi_log(1, 4, 4, "rssi(%d)is below threshold(%d), ignore!",
                     (int)rssi, minimum_rssi);
            g_rssi_threshold_failure = 1;
            return 0;
        }
    }

    if (!cnx_check_bssid_in_blacklist(FRAME_ADDR(frame, addr3)))
        return 1;

    wifi_log(1, 4, 4, "find the %02x:%02x:%02x:%02x:%02x:%02x in blacklist.\n",
             MAC_ARGS(FRAME_ADDR(frame, addr3)));
    g_in_blacklist_flag = 1;
    g_in_blacklist_scanned_again = 1;
    return 0;

threshold_failure:
    g_authmode_threshold_failure = 1;
    return 0;

incompatible:
    g_authmode_incompatible = 1;
    return 0;
}

#undef WPA_ADDR
#undef FRAME_ADDR
#undef VAP_ADDR
#undef MISC_ADDR
#undef NVS_ADDR
#undef PROFILE_ADDR
