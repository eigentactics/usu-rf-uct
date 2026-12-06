/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * scan_add_ssid_do.constprop.0 (ieee80211_scan.o): fill one scan result from a
 * received beacon or probe response.
 *
 * Retail ABI (as seen by scan_add_ssid.isra.0 and scan_parse_beacon):
 *   a0 entry, a1 frame (802.11 header), a2 parsed-IE record,
 *   a3 RSSI (stored as a byte), a4 RX halfword (stored as a halfword),
 *   a5 RX flag (stored as a byte). The callers forward these registers
 *   unchanged, so the parameters are register-width.
 *
 * Supported domain: g_ic.wpa_cb is non-NULL (the end of the body calls
 * through it without a check; a NULL table faults, see verify.py) and so is
 * g_ic.sta_vif. Element pointers in the parsed record are in-frame.
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/input.h"
#include "net80211/scan.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "net80211/wpa_funcs.h"

/* struct wpa_ie_data as wpa_parse_wpa_ie() fills it; only these fields are read. */
struct scan_wpa_ie_data {
    uint32_t proto;
    uint32_t pairwise_cipher;
    uint32_t group_cipher;
    uint32_t key_mgmt;
    uint16_t capabilities;
    uint8_t reserved[36 - 18];
};

typedef int (*scan_ie_parser_t)(const uint8_t *ie, size_t len, struct scan_wpa_ie_data *data);

/* The WAPI callback table in g_ic.wapi_cb: slot 1 parses the WAPI element. */
struct scan_wapi_funcs {
    void *reserved_0;
    int (*parse_ie)(const uint8_t *ie, uint32_t len, struct scan_wpa_ie_data *data);
};

extern int scan_check_hidden(const uint8_t *element);
extern void ieee80211_regdomain_update_in_scan(void *bss, const uint8_t *country);
extern void wifi_log(int module, int level, int tag, const char *format, ...);

#define PARSED_CHANNEL NET80211_PROFILE_OFFSET(channel)
#define PARSED_CAPINFO NET80211_PROFILE_OFFSET(capinfo)
#define PARSED_IES_LEN NET80211_PROFILE_OFFSET(ie_length)
#define PARSED_COUNTRY NET80211_PROFILE_OFFSET(country_ie)
#define PARSED_SSID NET80211_PROFILE_OFFSET(ssid_ie)
#define PARSED_RATES NET80211_PROFILE_OFFSET(rates_ie)
#define PARSED_XRATES NET80211_PROFILE_OFFSET(xrates_ie)
#define PARSED_WPA NET80211_PROFILE_OFFSET(wpa_ie)
#define PARSED_WAPI NET80211_PROFILE_OFFSET(wapi_ie)
#define PARSED_RSN NET80211_PROFILE_OFFSET(rsn_ie)
#define PARSED_HTCAP NET80211_PROFILE_OFFSET(htcap_ie)
#define PARSED_HTINFO NET80211_PROFILE_OFFSET(htinfo_ie)
#define PARSED_WPS NET80211_PROFILE_OFFSET(wps_ie)
#define PARSED_114 NET80211_PROFILE_OFFSET(parsed_114)
#define PARSED_LR_ONLY NET80211_PROFILE_OFFSET(lr_info)
#define PARSED_RSN_OVERRIDE NET80211_PROFILE_OFFSET(rsn_override_ie)

/* wpa_supplicant WPA_KEY_MGMT_* bits, WPA_PROTO_* and cipher values as tested by retail. */
enum {
    KM_IEEE8021X = 0x1,
    KM_PSK = 0x2,
    KM_PSK_ANY = 0x142,          /* PSK | PSK_SHA256 | SAE family tested together */
    KM_SAE_MASK = 0x4000c00,     /* SAE, FT_SAE, SAE_EXT_KEY */
    KM_PSK_SAE_MASK = 0x4000d42, /* KM_SAE_MASK | KM_PSK_ANY */
    KM_WPA_PSK = 0x102,          /* PSK | FT_PSK */
    KM_EAP_MASK = 0x81,          /* IEEE8021X | IEEE8021X_SHA256 */
    KM_EAP_SHA256 = 0x80,
    KM_OWE = 0x1000,
    KM_EAP_SUITE_B = 0x20000,
    KM_EAP_SUITE_B_192 = 0x400000,
    KM_FT_EAP_SHA384 = 0x800000,
    KM_IGNORED = 0x20,
    PROTO_WPA = 1,
    PROTO_RSN = 2,
    CIPHER_TKIP = 3,
    RSN_CAP_MFPC = 0x40,
    RSN_CAP_MFPR = 0x80,
    KEEP = -1,
};

#define VIF(field) offsetof(struct net80211_vap, field)

static inline const uint8_t *element(const uint8_t *parsed, unsigned offset)
{
    const uint8_t *ie;
    memcpy(&ie, parsed + offset, sizeof ie);
    return ie;
}

#define MAC6(b) (b)[0], (b)[1], (b)[2], (b)[3], (b)[4], (b)[5]
#define LOG_SEC(fmt, ...) wifi_log(1, 8, 4, fmt, MAC6(e->bssid), ##__VA_ARGS__)
#define LOG_INVALID(fmt, proto) \
    wifi_log(1, 8, 4, fmt, MAC6(e->bssid), (char *)e->ssid, (proto), akm, e->pairwise_cipher, e->group_cipher, caps)
#define LOG_INVALID_WARN(fmt, proto, pairwise) \
    wifi_log(1, 4, 2, fmt, MAC6(e->bssid), (char *)e->ssid, (proto), akm, (pairwise), e->group_cipher, caps)

static const char override_note[] = " [using override IE]";

/*
 * Authentication mode for scan_mode 3 (g_scan->priority == 3) with a
 * non-empty AKM set: no logs.
 */
static int classify_scan_only(uint32_t km, uint32_t proto, uint32_t akm, uint32_t caps)
{
    int mode;
    if (km & KM_EAP_SUITE_B) {
        mode = 10;
    } else if (km & KM_EAP_SHA256) {
        mode = 5;
        if (proto == PROTO_RSN) {
            if (akm == KM_EAP_SHA256 && (caps & RSN_CAP_MFPC))
                mode = 14;
            else
                mode = (caps & RSN_CAP_MFPR) ? 15 : 5;
        }
    } else if (km & KM_IEEE8021X) {
        mode = (proto & PROTO_RSN) ? 5 : 16;
    } else if (km & KM_SAE_MASK) {
        mode = 6 + ((km & KM_PSK_ANY) != 0);
    } else {
        uint32_t psk = km & KM_PSK_ANY;
        if (proto == 3 && psk) {
            mode = 4;
        } else if (proto != 3 && psk) {
            mode = proto == PROTO_WPA ? 2 : 3;
        } else if (km & KM_EAP_SUITE_B_192) {
            mode = 9;
        } else if (km & KM_FT_EAP_SHA384) {
            mode = 13;
        } else if (km & KM_OWE) {
            mode = 8;
        } else {
            mode = 17;
        }
    }
    if (km & KM_FT_EAP_SHA384) {
        if (mode == 7)
            return 21;
        if (mode == 6)
            return 20;
        if (mode == 3)
            return 19;
    }
    return mode;
}

static int sae_mode(uint32_t km, int sae_psk)
{
    if (sae_psk)
        return (km & KM_FT_EAP_SHA384) ? 21 : 7;
    return (km & KM_FT_EAP_SHA384) ? 20 : 6;
}

/* Enterprise AKMs (no PSK/SAE AKM): scan_mode != 3. */
static int classify_enterprise(const struct net80211_scan_bss *e, uint32_t km, uint32_t proto, uint32_t akm,
                               uint32_t caps)
{
    uint32_t pairwise = e->pairwise_cipher;
    uint32_t group = e->group_cipher;
    if (km & KM_OWE)
        return 8;
    if ((km & KM_EAP_SUITE_B) && proto == PROTO_RSN && (caps & RSN_CAP_MFPC) &&
        pairwise != CIPHER_TKIP && group != CIPHER_TKIP)
        return 10;
    if (km & KM_EAP_MASK) {
        if (proto == PROTO_RSN && (km & KM_EAP_SHA256)) {
            if (akm == KM_EAP_SHA256 && (caps & RSN_CAP_MFPC) && pairwise != CIPHER_TKIP && group != CIPHER_TKIP)
                return 14;
            if (caps & RSN_CAP_MFPR) {
                if (pairwise != CIPHER_TKIP)
                    return group == CIPHER_TKIP ? 5 : 15;
            } else if (pairwise != CIPHER_TKIP) {
                return 5;
            }
            if (caps & RSN_CAP_MFPC) {
                LOG_INVALID_WARN("Invalid AP(%02x:%02x:%02x:%02x:%02x:%02x) SSID=%s: PMF Required but TKIP pairwise "
                                 "cipher. proto=0x%x keymgmt=0x%x pairwise=%d group=%d rsn_cap=0x%x",
                                 PROTO_RSN, CIPHER_TKIP);
                return KEEP;
            }
            LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x): TKIP pairwise cipher is a WPA security level, falling back "
                    "to WPA_ENTERPRISE");
            return 16;
        }
        if (proto != PROTO_RSN && !(proto & PROTO_RSN))
            return 16;
        if (caps & RSN_CAP_MFPC) {
            if (pairwise != CIPHER_TKIP)
                return 5;
            LOG_INVALID_WARN("Invalid AP(%02x:%02x:%02x:%02x:%02x:%02x) SSID=%s: PMF Required but TKIP pairwise "
                             "cipher. proto=0x%x keymgmt=0x%x pairwise=%d group=%d rsn_cap=0x%x",
                             proto, pairwise);
            return KEEP;
        }
        if (pairwise != CIPHER_TKIP)
            return 5;
        LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x): TKIP pairwise cipher is a WPA security level, falling back to "
                "WPA_ENTERPRISE");
        return 16;
    }
    if ((km & KM_EAP_SUITE_B_192) && (caps & RSN_CAP_MFPC) && (proto & PROTO_RSN))
        return 9;
    if ((km & KM_FT_EAP_SHA384) && (caps & RSN_CAP_MFPC) && (proto & PROTO_RSN))
        return 13;
    LOG_INVALID("Invalid AP(%02x:%02x:%02x:%02x:%02x:%02x) SSID=%s: Unable to determine authmode. proto=0x%x "
                "keymgmt=0x%x pairwise=%d group=%d rsn_cap=0x%x", proto);
    return KEEP;
}

/* WPA (proto 1) element with a PSK/SAE AKM or no AKM: scan_mode != 3. */
static int classify_wpa(const struct net80211_scan_bss *e, uint32_t km, uint32_t akm)
{
    if (km & KM_WPA_PSK)
        return 2;
    LOG_SEC("Invalid AP(%02x:%02x:%02x:%02x:%02x:%02x) SSID=%s: WPA proto but no PSK AKM. proto=0x%x keymgmt=0x%x",
            (char *)e->ssid, PROTO_WPA, akm);
    return KEEP;
}

/* RSN only (proto 2). */
static int classify_rsn(const struct net80211_scan_bss *e, uint32_t km, uint32_t akm, uint32_t caps)
{
    uint32_t pairwise = e->pairwise_cipher;
    uint32_t group = e->group_cipher;
    int no_tkip = pairwise != CIPHER_TKIP && group != CIPHER_TKIP;
    if (km & KM_SAE_MASK) {
        int mfpr = (caps & RSN_CAP_MFPR) != 0;
        if (mfpr && no_tkip && (km & KM_PSK_ANY))
            return sae_mode(km, 1);
        if ((caps & RSN_CAP_MFPC) && no_tkip)
            return sae_mode(km, 0);
        if (!(km & KM_PSK_ANY)) {
            LOG_INVALID("Invalid AP(%02x:%02x:%02x:%02x:%02x:%02x) SSID=%s: WPA3 requirements not met. proto=0x%x "
                        "keymgmt=0x%x pairwise=%d group=%d rsn_cap=0x%x", PROTO_RSN);
            return KEEP;
        }
        if (pairwise == CIPHER_TKIP) {
            if (caps & RSN_CAP_MFPC) {
                LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x): PMF required but TKIP-only pairwise in RSN IE, invalid "
                        "RSN config");
                return KEEP;
            }
            LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x): TKIP pairwise cipher is a WPA security level, falling back "
                    "to WPA_PSK");
            return 2;
        }
        LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x) does not fulfill WPA3 specification requirements, falling back to "
                "WPA2_PSK");
        return ((km & KM_FT_EAP_SHA384) && mfpr) ? 19 : 3;
    }
    if (!(km & KM_PSK_ANY)) {
        LOG_INVALID("Invalid AP(%02x:%02x:%02x:%02x:%02x:%02x) SSID=%s: Unexpected configuration. proto=0x%x "
                    "keymgmt=0x%x pairwise=%d group=%d rsn_cap=0x%x", PROTO_RSN);
        return KEEP;
    }
    if (pairwise == CIPHER_TKIP) {
        if (caps & RSN_CAP_MFPC) {
            LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x): PMF required but TKIP-only pairwise in RSN IE, invalid RSN "
                    "config");
            return KEEP;
        }
        LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x): TKIP pairwise cipher is a WPA security level, falling back to "
                "WPA_PSK");
        return 2;
    }
    return ((km & KM_FT_EAP_SHA384) && (caps & RSN_CAP_MFPR)) ? 19 : 3;
}

/* WPA and RSN (proto 3). rsn_akm is the AKM set of the RSN (and override) element alone. */
static int classify_mixed(const struct net80211_scan_bss *e, const uint8_t *parsed, uint32_t km, uint32_t akm,
                          uint32_t caps, uint32_t rsn_akm)
{
    uint32_t pairwise = e->pairwise_cipher;
    const char *note = element(parsed, PARSED_RSN_OVERRIDE) ? override_note : "";
    if (km & KM_SAE_MASK) {
        int no_tkip = pairwise != CIPHER_TKIP && e->group_cipher != CIPHER_TKIP;
        if ((caps & RSN_CAP_MFPR) && no_tkip && (rsn_akm & KM_PSK_ANY)) {
            LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x) RSN(SAE+PSK)+WPA%s, classifying as WPA2_WPA3_PSK", note);
            return sae_mode(km, 1);
        }
        if ((caps & RSN_CAP_MFPC) && no_tkip) {
            LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x) RSN(SAE)+WPA%s, classifying as WPA3_PSK", note);
            return sae_mode(km, 0);
        }
        if (!(km & KM_PSK_ANY)) {
            LOG_INVALID("Invalid AP(%02x:%02x:%02x:%02x:%02x:%02x) SSID=%s: WPA3 requirements not met. proto=0x%x "
                        "keymgmt=0x%x pairwise=%d group=%d rsn_cap=0x%x", 3);
            return KEEP;
        }
        if (pairwise == CIPHER_TKIP) {
            if (caps & RSN_CAP_MFPC)
                LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x): PMF required but TKIP-only pairwise in RSN IE, using WPA "
                        "IE fallback");
            else
                LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x): TKIP pairwise cipher is a WPA security level, falling "
                        "back to WPA_PSK");
            return 2;
        }
        LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x) does not fulfill WPA3 specification requirements, falling back to "
                "WPA_WPA2_PSK");
        return 4;
    }
    if (!(km & KM_PSK_ANY)) {
        LOG_INVALID("Invalid AP(%02x:%02x:%02x:%02x:%02x:%02x) SSID=%s: Unexpected configuration for proto=WPA|RSN. "
                    "proto=0x%x keymgmt=0x%x pairwise=%d group=%d rsn_cap=0x%x", 3);
        return KEEP;
    }
    if (pairwise != CIPHER_TKIP)
        return 4;
    if (caps & RSN_CAP_MFPC)
        LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x): PMF required but TKIP-only pairwise in RSN IE, using WPA IE "
                "fallback");
    else
        LOG_SEC("AP(%02x:%02x:%02x:%02x:%02x:%02x): TKIP pairwise cipher is a WPA security level, falling back to "
                "WPA_PSK");
    return 2;
}

static int parse_security_ie(const uint8_t *ie, int scan_only, struct scan_wpa_ie_data *data,
                             const char *failed, const char *missing)
{
    const struct wpa_funcs *wpa = g_ic.wpa_cb;
    if (wpa == NULL || wpa->wpa_parse_wpa_ie == NULL) {
        wifi_log(1, 8, 1, missing);
        return -1;
    }
    scan_ie_parser_t parse = (scan_ie_parser_t)wpa->wpa_parse_wpa_ie;
    if (scan_only && wpa->wpa_parse_wpa_ie_scan_only != NULL)
        parse = (scan_ie_parser_t)wpa->wpa_parse_wpa_ie_scan_only;
    if (parse(ie, ie[1] + 2, data) != 0) {
        wifi_log(1, 8, 1, failed);
        return -1;
    }
    return 0;
}

void scan_add_ssid_do(struct net80211_scan_bss *e, const uint8_t *frame, const uint8_t *parsed, int rssi,
                      int rx_info, uint32_t rx_flag)
{
    struct scan_wpa_ie_data wpa_data, rsn_data, ovr_data;
    memset(&rsn_data, 0, sizeof rsn_data);
    memset(&ovr_data, 0, sizeof ovr_data);
    e->authmode = WIFI_AUTH_UNKNOWN;
    int scan_only = g_scan != NULL && g_scan->priority == 3;
    memcpy(e->bssid, frame + offsetof(struct net80211_frame, addr2),
           sizeof e->bssid);
    memset(e->ssid, 0, sizeof e->ssid);

    const uint8_t *ssid = element(parsed, PARSED_SSID);
    uint8_t ssid_len;
    if (scan_check_hidden(ssid)) {
        e->hidden = 1;
        ssid_len = 0;
    } else {
        e->hidden = 0;
        /* Retail copies the element's own length; an element longer than 32 bytes
           overruns ssid[] into the following fields (and past the entry). */
        strncpy((char *)e->ssid, (const char *)ssid + 2, ssid[1]);
        ssid_len = element(parsed, PARSED_SSID)[1];
    }
    e->ssid_len = ssid_len;
    e->second = WIFI_SECOND_CHAN_NONE;
    const uint8_t *ht = element(parsed, PARSED_HTINFO);
    if (ht != NULL) {
        const uint8_t *info = ht[0] == IEEE80211_ELEMID_VENDOR
                                  ? ht + 4 : ht;  /* vendor HT element: skip OUI and type */
        uint8_t ht_param = info[3];
        if (ht_param & 4) {
            ht_param &= 3;
            if (ht_param == 1)
                e->second = WIFI_SECOND_CHAN_ABOVE;
            else if (ht_param == 3)
                e->second = WIFI_SECOND_CHAN_BELOW;
        }
    }
    e->rssi = (int8_t)rssi;
    e->rx_info = (uint16_t)rx_info;
    e->primary = parsed[PARSED_CHANNEL];
    memcpy(&e->parsed_114, parsed + PARSED_114, sizeof e->parsed_114);

    uint32_t proto = 0, km = 0;
    const uint8_t *ie = element(parsed, PARSED_WPA);
    if (ie != NULL && parse_security_ie(ie, scan_only, &wpa_data, "Failed to parse WPA IE",
                                        "wpa_parse_wpa_ie function not found") == 0) {
        proto = wpa_data.proto;
        km = wpa_data.key_mgmt;
        e->pairwise_cipher = wpa_data.pairwise_cipher;
        e->group_cipher = wpa_data.group_cipher;
    }
    ie = element(parsed, PARSED_RSN);
    if (ie != NULL && parse_security_ie(ie, scan_only, &rsn_data, "Failed to parse RSN IE",
                                        "wpa_parse_wpa_ie function not found") == 0) {
        proto |= rsn_data.proto;
        km |= rsn_data.key_mgmt;
        e->pairwise_cipher = rsn_data.pairwise_cipher;
        e->group_cipher = rsn_data.group_cipher;
    }
    int use_override = 0;
    ie = element(parsed, PARSED_RSN_OVERRIDE);
    if (ie != NULL && parse_security_ie(ie, scan_only, &ovr_data, "Failed to parse rsne_override_ie",
                                        "wpa_parse_wpa_ie function not found") == 0) {
        use_override = 1;
        proto |= ovr_data.proto;
        km |= ovr_data.key_mgmt;
        e->pairwise_cipher = ovr_data.pairwise_cipher;
        e->group_cipher = ovr_data.group_cipher;
    }
    ie = element(parsed, PARSED_WAPI);
    if (ie != NULL) {
        const struct scan_wapi_funcs *wapi = g_ic.wapi_cb;
        /* Retail truncates the element length + 2 to a byte here. */
        if (wapi != NULL && wapi->parse_ie != NULL &&
            wapi->parse_ie(ie, (uint8_t)(ie[1] + 2), &wpa_data) == 0) {
            proto |= wpa_data.proto;
            km |= wpa_data.key_mgmt;
        }
    }

    uint32_t rsn_akm = rsn_data.key_mgmt;
    uint32_t caps;
    if (use_override) {
        rsn_akm |= ovr_data.key_mgmt;
        caps = ovr_data.capabilities;
    } else {
        caps = rsn_data.capabilities;
    }
    uint32_t akm = km & ~(uint32_t)KM_IGNORED;
    int mode;
    int open_or_wep = (parsed[PARSED_CAPINFO] &
                       (int)IEEE80211_CAPINFO_PRIVACY)
                          ? WIFI_AUTH_WEP : WIFI_AUTH_OPEN;
    if (scan_only) {
        mode = akm == 0 ? open_or_wep : classify_scan_only(km, proto, akm, caps);
    } else if (akm != 0 && !(km & KM_PSK_SAE_MASK)) {
        mode = classify_enterprise(e, km, proto, akm, caps);
    } else if (proto == 0) {
        mode = open_or_wep;
    } else if (proto == PROTO_WPA) {
        mode = classify_wpa(e, km, akm);
    } else if (proto == PROTO_RSN) {
        mode = classify_rsn(e, km, akm, caps);
    } else if (proto == 3) {
        mode = classify_mixed(e, parsed, km, akm, caps, rsn_akm);
    } else {
        mode = KEEP;
    }
    if (mode != KEEP)
        e->authmode = (uint8_t)mode;

    if (element(parsed, PARSED_WPS) != NULL)
        e->wps = 1;
    uint32_t phy = WIFI_PROTOCOL_LR;
    if (parsed[PARSED_LR_ONLY] == 0) {
        phy = 0;
        const uint8_t *rates = element(parsed, PARSED_RATES);
        if (rates != NULL) {
            for (int i = 0; i < rates[1]; i++) {
                uint8_t rate = rates[2 + i];
                if (rate == 0x82)
                    phy |= WIFI_PROTOCOL_11B;
                else if ((rate & 0x7f) == 12)
                    phy |= WIFI_PROTOCOL_11G;
            }
        }
        if (element(parsed, PARSED_XRATES) != NULL)
            phy |= WIFI_PROTOCOL_11G;
        if (element(parsed, PARSED_HTCAP) != NULL)
            phy |= WIFI_PROTOCOL_11N;
    }
    e->phy_mode = phy;
    ieee80211_regdomain_update_in_scan(e, element(parsed, PARSED_COUNTRY));
    e->rx_flag = (uint8_t)rx_flag;

    const struct wpa_funcs *wpa = g_ic.wpa_cb;
    if (wpa->wpa_sta_rx_mgmt != NULL &&
        g_ic.sta_vif[VIF(connect_status)] != NET80211_CONNECT_STATUS_CONNECTED) {
        uint32_t ies_len;
        memcpy(&ies_len, parsed + PARSED_IES_LEN, sizeof ies_len);
        wpa->wpa_sta_rx_mgmt(IEEE80211_FC0_SUBTYPE_PROBE_RESP >> 4,
                            (uint8_t *)frame + sizeof(struct net80211_frame),
                            ies_len + sizeof(struct net80211_beacon_body),
                            (uint8_t *)frame + offsetof(struct net80211_frame, addr2),
                            e->rssi, e->primary, 0);
    }
}
