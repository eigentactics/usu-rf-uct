/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/input.h"
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"

extern uint8_t g_authmode_threshold_failure;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int sta_is_11r_enabled(void);
extern int sta_is_wifi_ent_enabled(void);
extern int sta_is_wpa3_enabled(void);
extern int is_rsne_override_oui(const uint8_t *);
extern uint32_t rsn_cipher(const uint8_t *, uint8_t *);
extern int ieee80211_better_rsn_pairwise_cipher(uint32_t);

/* RSN Capabilities bits (IEEE 802.11-2020 9.4.2.24.4). */
#define RSN_CAP_MFPR               0x0040u
#define RSN_CAP_MFPC               0x0080u
#define RSN_CAP_SPP_AMSDU_CAPABLE  0x0400u
#define RSN_CAP_SPP_AMSDU_REQUIRED 0x0800u

/*
 * AKM mask bits that rsn_akm_mask() assigns to each AKM suite selector
 * (00-0F-AC:n, or 50-6F-9A:2 for DPP).
 */
#define AKM_8021X              0x00010u /* 00-0F-AC:1 */
#define AKM_PSK                0x00020u /* 00-0F-AC:2 */
#define AKM_PSK_SHA256         0x00100u /* 00-0F-AC:6 */
#define AKM_SAE                0x00200u /* 00-0F-AC:8 */
#define AKM_8021X_SHA256       0x00400u /* 00-0F-AC:5 */
#define AKM_8021X_SUITE_B_192  0x02000u /* 00-0F-AC:12 */
#define AKM_FT_PSK             0x04000u /* 00-0F-AC:4 */
#define AKM_OWE                0x08000u /* 00-0F-AC:18 */
#define AKM_SAE_EXT_KEY        0x10000u /* 00-0F-AC:24 */
#define AKM_DPP                0x20000u /* 50-6F-9A:2 */
#define AKM_FT_SAE             0x40000u /* 00-0F-AC:9 */

/* No usable AKM: one past enum net80211_authmode; checked as "invalid akm". */
#define AUTHMODE_INVALID 19

/* sta_security.auth_word: dot11_authmode in the low byte, authmode in the high. */
#define AUTH_WORD(dot11_authmode, authmode) ((unsigned)(authmode) << 8 | (dot11_authmode))

static unsigned load_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void store_le16(uint8_t *p, unsigned value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

static uint32_t rsn_akm_mask(uint32_t selector)
{
    /* Indexed by 00-0F-AC suite type - 1. */
    static const uint32_t mask[24] = {
        [0] = AKM_8021X, [1] = AKM_PSK, [3] = AKM_FT_PSK,
        [4] = AKM_8021X_SHA256, [5] = AKM_PSK_SHA256, [7] = AKM_SAE,
        [8] = AKM_FT_SAE, [11] = AKM_8021X_SUITE_B_192, [17] = AKM_OWE,
        [23] = AKM_SAE_EXT_KEY,
    };

    switch (selector) {
    case 0x029a6f50: return AKM_DPP;
    case 0x01ac0f00: return mask[0];
    case 0x02ac0f00: return mask[1];
    case 0x04ac0f00: return mask[3];
    case 0x05ac0f00: return mask[4];
    case 0x06ac0f00: return mask[5];
    case 0x08ac0f00: return mask[7];
    case 0x09ac0f00: return mask[8];
    case 0x0cac0f00: return mask[11];
    case 0x12ac0f00: return mask[17];
    case 0x18ac0f00: return mask[23];
    default:         return 0;
    }
}

static int legacy_pmf_cipher(unsigned cipher)
{
    return cipher == NET80211_CIPHER_CCMP ||
           cipher == NET80211_CIPHER_GCMP ||
           cipher == NET80211_CIPHER_GCMP_256;
}

int ieee80211_parse_rsn(struct net80211_scan_profile *profile,
                        const uint8_t *ie)
{
    const uint8_t *p;
    int remaining;
    unsigned count;
    unsigned caps = 0;
    unsigned pmf_enabled, pmf_required, threshold;
    unsigned default_pairwise = 1, default_akm = 1;
    uint32_t akm = 0, cipher;
    uint8_t cipher_arg = 0;

    if (!ie)
        return 0;

    g_ic.sta_security.group_cipher = NET80211_CIPHER_CCMP;
    g_ic.sta_security.pairwise_cipher = NET80211_CIPHER_CCMP;
    store_le16((uint8_t *)&g_ic.sta_security.auth_word, AUTH_WORD(3, NET80211_AUTH_WPA2_ENT));
    g_ic.sta_security.mgmt_group_cipher = NET80211_CIPHER_AES_CMAC_128;

    pmf_enabled = g_wifi_nvs->sta_pmf_e;
    pmf_required = g_wifi_nvs->sta_pmf_r ? 1u : g_ic.transition_disable[1];
    remaining = ie[1];
    if (remaining == 1) {
        wifi_log(1, 8, 4, "rsn: %s truncated", "version");
        return 0;
    }

    p = ie + 2;
    if (is_rsne_override_oui(ie)) {
        p = ie + 6;
        remaining -= 4;
    }

    if (load_le16(p) != 1) {
        wifi_log(1, 8, 4, "rsn: invalid version");
        return 0;
    }
    if (remaining == 2) {
        wifi_log(1, 8, 4, "rsn: end version");
        goto no_capabilities;
    }
    if ((unsigned)(remaining - 3) <= 2) {
        wifi_log(1, 8, 4, "rsn: %s truncated", "group cipher suite");
        return 0;
    }

    cipher = rsn_cipher(p + 2, &cipher_arg);
    if ((cipher & ~(uint32_t)NET80211_CIPHER_INVALID) == 0)
        goto incompatible;
    g_ic.sta_security.group_cipher = (uint8_t)cipher;
    if (remaining == 6) {
        wifi_log(1, 8, 4, "rsn: end gcipher");
        goto no_capabilities;
    }
    if (remaining == 7) {
        wifi_log(1, 8, 4, "rsn: %s truncated", "pairwise cipher suite count");
        return 0;
    }

    count = load_le16(p + 6);
    p += 8;
    remaining -= 8;
    if (count != 0) {
        if (remaining > 0 && remaining < 4) {
            wifi_log(1, 8, 4, "rsn: %s truncated", "pairwise cipher suite");
            return 0;
        }
        g_ic.sta_security.pairwise_cipher = NET80211_CIPHER_INVALID;
        for (unsigned i = 0; i < count && remaining > 0; ++i) {
            cipher = rsn_cipher(p, &cipher_arg);
            if (cipher != NET80211_CIPHER_INVALID &&
                ieee80211_better_rsn_pairwise_cipher(cipher))
                g_ic.sta_security.pairwise_cipher = (uint8_t)cipher;
            p += 4;
            remaining -= 4;
        }
        default_pairwise = 0;
    } else if (remaining == 0) {
        wifi_log(1, 8, 4, "rsn: end pcipher counter");
        goto no_capabilities;
    }

    if (g_ic.sta_security.pairwise_cipher == NET80211_CIPHER_INVALID) {
        wifi_log(1, 8, 4, "invalid pcipher");
        goto incompatible;
    }
    if (remaining == 0) {
        wifi_log(1, 8, 4, "rsn: end pcipher");
        goto no_capabilities;
    }
    if (remaining == 1) {
        wifi_log(1, 8, 4, "rsn: %s truncated", "AKM suite count");
        return 0;
    }

    count = load_le16(p);
    p += 2;
    remaining -= 2;
    if (count != 0) {
        if (remaining > 0 && remaining < 4) {
            wifi_log(1, 8, 4, "rsn: %s truncated", "AKM suite");
            return 0;
        }
        g_ic.sta_security.authmode = AUTHMODE_INVALID;
        for (unsigned i = 0; i < count && remaining > 0; ++i) {
            akm |= rsn_akm_mask(load_le32(p));
            p += 4;
            remaining -= 4;
        }
        default_akm = 0;
    } else if (remaining == 0) {
        wifi_log(1, 8, 4, "rsn: end pcipher counter");
        goto no_capabilities;
    }

    store_le32((uint8_t *)&profile->akm, akm);
    if (remaining == 0)
        goto no_capabilities;
    if (remaining == 1) {
        wifi_log(1, 8, 4, "rsn: %s truncated", "Cap");
        return 0;
    }
    caps = load_le16(p);
    if (remaining != 2) {
        int pmkid_bytes;

        if (remaining == 3) {
            wifi_log(1, 8, 4, "rsn: %s truncated", "PMKID count");
            return 0;
        }
        pmkid_bytes = (int)(16u * load_le16(p + 2));
        remaining -= 4;
        if (remaining > 0 && remaining < pmkid_bytes) {
            wifi_log(1, 8, 4, "rsn: %s truncated", "PMKID list");
            return 0;
        }
        remaining -= pmkid_bytes;
        if (remaining != 0) {
            if (!pmf_enabled)
                goto pmf_disabled;
            if ((unsigned)(remaining - 1) <= 2) {
                wifi_log(1, 8, 4, "rsn: %s truncated",
                         "Group Mgmt cipher suite");
                return 0;
            }
            cipher = rsn_cipher(p + 4 + pmkid_bytes, &cipher_arg);
            if (cipher != 9 && cipher != 13 && cipher != 14) {
                wifi_log(1, 32, 2, "Unsupported Group Mgmt cipher %d", (int)cipher);
                goto incompatible;
            }
            g_ic.sta_security.mgmt_group_cipher = (uint8_t)cipher;
        }
    }

    if (!pmf_enabled)
        goto pmf_disabled;
    if (!(caps & RSN_CAP_MFPC)) {
        if (pmf_required)
            goto missing_pmf;
        goto select_akm;
    }
    if (legacy_pmf_cipher(g_ic.sta_security.pairwise_cipher)) {
        store_le16((uint8_t *)&g_ic.sta_security.pmf_config, 1);
        goto select_akm;
    }
    if (caps & RSN_CAP_MFPR) {
        wifi_log(1, 32, 2, "PMF required but TKIP-only pairwise in RSN IE%s",
                 load_le32((const uint8_t *)&profile->wpa_ie) ?
                 ", will try fallback with WPA IE" : "");
        return 0;
    }
    if (!legacy_pmf_cipher(g_ic.sta_security.group_cipher) &&
        (akm == AKM_OWE || akm == AKM_SAE_EXT_KEY || akm == AKM_SAE ||
         akm == AKM_FT_SAE || akm == (AKM_FT_SAE | AKM_SAE_EXT_KEY | AKM_SAE))) {
        wifi_log(1, 32, 2, "Rejecting PMF incapable ciphers for OWE/WPA3-Personal only auth mode");
        return 0;
    }
    wifi_log(1, 32, 2, "Pairwise cipher must be AES-CCM/GCM for PMF %d,  Disable PMF for this connection.", (int)g_ic.sta_security.pairwise_cipher);
    store_le16((uint8_t *)&g_ic.sta_security.pmf_config, 0);
    goto select_akm;

no_capabilities:
    if (pmf_enabled && pmf_required)
        goto missing_pmf;
    caps = 0;
    goto select_akm;

pmf_disabled:
    if (caps & RSN_CAP_MFPR)
        goto incompatible;

select_akm:
    if (caps & RSN_CAP_SPP_AMSDU_CAPABLE)
        profile->spp_amsdu_capable = 1;
    if (caps & RSN_CAP_SPP_AMSDU_REQUIRED)
        profile->spp_amsdu_required = 1;

    if (sta_is_wifi_ent_enabled() && (akm & AKM_8021X_SUITE_B_192) &&
        load_le32((const uint8_t *)&g_ic.wpa2_cb) && load_le16((uint8_t *)&g_ic.sta_security.pmf_config) && (caps & RSN_CAP_MFPR)) {
        g_ic.sta_security.authmode = NET80211_AUTH_WPA2_ENT_SHA384_SUITE_B;
        profile->authmode = WIFI_AUTH_WPA3_ENT_192;
        goto check_enterprise_akm;
    }

    if ((akm & AKM_DPP) && pmf_enabled && (caps & RSN_CAP_MFPC) && g_ic.sta_dpp_configured)
        goto select_dpp;

    if (akm & (AKM_FT_SAE | AKM_SAE_EXT_KEY | AKM_SAE)) {
        const char *error;
        unsigned level;

        if (!sta_is_wpa3_enabled() || !load_le16((uint8_t *)&g_ic.sta_security.pmf_config) ||
            g_ic.sta_security.group_cipher == 1) {
            if (akm & AKM_PSK_SHA256) {
                wifi_log(1, 4, 4, "AP does not fulfill WPA3 requirements. Using auth WPA2_AUTH_PSK_SHA256");
                goto select_psk_sha256;
            }
            if (akm & AKM_PSK) {
                wifi_log(1, 4, 4, "AP does not fulfill WPA3 requirements. Using auth WPA2_AUTH_PSK");
                goto select_psk;
            }
            error = "AP does not fulfill WPA3 requirements Invalid AP configuration";
            level = 4;
        } else if ((caps & RSN_CAP_MFPC) && (akm & (AKM_FT_PSK | AKM_PSK_SHA256 | AKM_PSK))) {
            if (akm & AKM_SAE_EXT_KEY) {
                store_le16((uint8_t *)&g_ic.sta_security.auth_word, AUTH_WORD(6, NET80211_AUTH_WPA3_PSK_EXT_KEY));
                profile->authmode = WIFI_AUTH_WPA2_WPA3_PSK;
                goto check_akm;
            }
            if (akm & AKM_FT_SAE) {
                if (g_wifi_nvs->sta_ft && sta_is_11r_enabled()) {
                    store_le16((uint8_t *)&g_ic.sta_security.auth_word, AUTH_WORD(6, NET80211_AUTH_WPA3_FT_SAE));
                    profile->authmode = WIFI_AUTH_WPA2_WPA3_PSK;
                    goto check_akm;
                }
                if (!(akm & AKM_SAE)) {
                    if (akm & (AKM_PSK_SHA256 | AKM_PSK)) {
                        g_ic.sta_security.authmode = (akm & AKM_PSK_SHA256) ? NET80211_AUTH_WPA2_PSK_SHA256 : NET80211_AUTH_WPA2_PSK;
                        wifi_log(1, 4, 2, "FT-SAE present but FT disabled, falling back to WPA2-PSK");
                        goto set_psk_authmode;
                    }
                    error = "Only FT AKMs present but FT disabled, cannot connect";
                    level = 2;
                    goto reject_akm;
                }
            }
            if (akm & AKM_SAE) {
                store_le16((uint8_t *)&g_ic.sta_security.auth_word, AUTH_WORD(6, NET80211_AUTH_WPA3_PSK));
                profile->authmode = WIFI_AUTH_WPA2_WPA3_PSK;
            }
            goto check_akm;
        } else if (caps & RSN_CAP_MFPR) {
            if (akm & AKM_SAE_EXT_KEY) {
                g_ic.sta_security.authmode = NET80211_AUTH_WPA3_PSK_EXT_KEY;
            } else if (akm & AKM_FT_SAE) {
                if (g_wifi_nvs->sta_ft && sta_is_11r_enabled()) {
                    g_ic.sta_security.authmode = NET80211_AUTH_WPA3_FT_SAE;
                } else if (akm & AKM_SAE) {
                    g_ic.sta_security.authmode = NET80211_AUTH_WPA3_PSK;
                } else {
                    error = "FT-SAE present but FT disabled, cannot use WPA3-only profile";
                    level = 2;
                    goto reject_akm;
                }
            } else if (akm & AKM_SAE) {
                g_ic.sta_security.authmode = NET80211_AUTH_WPA3_PSK;
            }
            g_ic.sta_security.dot11_authmode = 6;
            profile->authmode = WIFI_AUTH_WPA3_PSK;
            goto check_akm;
        } else {
            error = "WPA3 AP does not have PMF-required capability in RSNE";
            level = 4;
        }

reject_akm:
        wifi_log(1, 4, level, error);
        g_ic.sta_security.authmode = AUTHMODE_INVALID;
        goto incompatible;
    }

    if ((akm & AKM_OWE) && pmf_enabled) {
        if (!(caps & RSN_CAP_MFPR)) {
            wifi_log(1, 4, 4, "Rejecting OWE AP as it does not advertise PMF-required RSN capability");
            g_ic.sta_security.authmode = AUTHMODE_INVALID;
            goto incompatible;
        }
        store_le16((uint8_t *)&g_ic.sta_security.auth_word, AUTH_WORD(9, NET80211_AUTH_WPA3_OWE));
        profile->authmode = WIFI_AUTH_OWE;
        goto check_akm;
    }

    if (sta_is_wifi_ent_enabled() && load_le32((const uint8_t *)&g_ic.wpa2_cb) && (akm & (AKM_8021X_SHA256 | AKM_8021X))) {
        if (!load_le16((uint8_t *)&g_ic.sta_security.pmf_config) || g_ic.sta_security.group_cipher == 1) {
            g_ic.sta_security.authmode = (akm & AKM_8021X_SHA256) ? NET80211_AUTH_WPA2_ENT_SHA256 : NET80211_AUTH_WPA2_ENT;
            profile->authmode = WIFI_AUTH_WPA2_ENTERPRISE;
        } else if (!(akm & AKM_8021X_SHA256)) {
            g_ic.sta_security.authmode = NET80211_AUTH_WPA2_ENT;
            profile->authmode = WIFI_AUTH_WPA2_ENTERPRISE;
        } else if (load_le32((const uint8_t *)&profile->wpa_ie)) {
            g_ic.sta_security.authmode = NET80211_AUTH_WPA2_ENT_SHA256;
            profile->authmode = WIFI_AUTH_WPA2_ENTERPRISE;
        } else {
            if (akm == AKM_8021X_SHA256 && (caps & RSN_CAP_MFPR))
                profile->authmode = WIFI_AUTH_WPA3_ENTERPRISE;
            else if (caps & RSN_CAP_MFPC)
                profile->authmode = WIFI_AUTH_WPA2_WPA3_ENTERPRISE;
            else
                profile->authmode = WIFI_AUTH_WPA2_ENTERPRISE;
            g_ic.sta_security.authmode = NET80211_AUTH_WPA2_ENT_SHA256;
        }
        goto check_enterprise_akm;
    }

    if (akm & AKM_FT_PSK) {
        if (g_wifi_nvs->sta_ft && sta_is_11r_enabled()) {
            store_le16((uint8_t *)&g_ic.sta_security.auth_word, AUTH_WORD(8, NET80211_AUTH_WPA2_FT_PSK));
            goto set_psk_authmode;
        }
        if (akm & AKM_PSK_SHA256) {
            wifi_log(1, 4, 2, "FT-PSK present but FT disabled, falling back to WPA2-PSK");
            goto select_psk_sha256;
        }
        if (akm & AKM_PSK) {
            wifi_log(1, 4, 2, "FT-PSK present but FT disabled, falling back to WPA2-PSK");
            goto select_psk;
        }
        wifi_log(1, 4, 2, "FT-PSK present but FT disabled, cannot connect");
        g_ic.sta_security.authmode = AUTHMODE_INVALID;
        goto incompatible;
    }
    if (akm & AKM_PSK_SHA256)
        goto select_psk_sha256;
    if (akm & AKM_PSK)
        goto select_psk;
    if ((akm & AKM_DPP) && pmf_enabled) {
        if (!(caps & RSN_CAP_MFPR)) {
            wifi_log(1, 4, 4, "Rejecting DPP AP as it does not advertise PMF-required RSN capability");
            g_ic.sta_security.authmode = AUTHMODE_INVALID;
            goto incompatible;
        }
        if (g_ic.sta_dpp_configured)
            goto select_dpp;
        wifi_log(1, 4, 4, "DPP-only AP but no DPP credentials");
        g_ic.sta_security.authmode = AUTHMODE_INVALID;
        goto incompatible;
    }
    goto check_akm;

select_dpp:
    g_ic.sta_security.authmode = NET80211_AUTH_WPA3_DPP;
    profile->authmode = WIFI_AUTH_DPP;
    goto check_akm;

select_psk_sha256:
    g_ic.sta_security.authmode = NET80211_AUTH_WPA2_PSK_SHA256;
    goto set_psk_authmode;

select_psk:
    g_ic.sta_security.authmode = NET80211_AUTH_WPA2_PSK;

set_psk_authmode:
    profile->authmode = WIFI_AUTH_WPA2_PSK;

check_akm:
    if (load_le32((const uint8_t *)&g_ic.wpa2_cb))
        goto check_enterprise_akm;
    if (g_ic.sta_security.authmode == AUTHMODE_INVALID) {
        if (akm & (AKM_8021X_SUITE_B_192 | AKM_8021X_SHA256 | AKM_8021X))
            wifi_log(1, 8, 4, "AKM mismatch: AP is Enterprise");
        else
            wifi_log(1, 8, 4, "invalid akm");
        goto incompatible;
    }
    goto finish_akm;

check_enterprise_akm:
    if (g_ic.sta_security.authmode != NET80211_AUTH_WPA2_ENT && g_ic.sta_security.authmode != NET80211_AUTH_WPA2_ENT_SHA256 && g_ic.sta_security.authmode != NET80211_AUTH_WPA2_ENT_SHA384_SUITE_B) {
        wifi_log(1, 8, 4, "AKM mismatch: AP is not Enterprise");
        goto incompatible;
    }

finish_akm:
    if (g_ic.sta_security.authmode == NET80211_AUTH_WPA3_OWE) {
        if (!g_wifi_nvs->sta_owe) {
            profile->incompatible = 1;
            wifi_log(1, 8, 4, "OWE beacon received but OWE is not enabled");
            return 0;
        }
    } else if (g_ic.sta_security.authmode == AUTHMODE_INVALID) {
        goto incompatible;
    }

    if (default_akm || default_pairwise) {
        wifi_log(1, 8, 4, "RSNE no completed: akm=%d pairwise=%d",
                 default_akm, default_pairwise);
        g_ic.sta_security.ap_notify_completed_rsne = 0;
    } else {
        g_ic.sta_security.ap_notify_completed_rsne = 1;
    }

    if (g_ic.sta_security.pairwise_cipher == NET80211_CIPHER_TKIP) {
        if (profile->authmode == WIFI_AUTH_WPA2_PSK) {
            wifi_log(1, 32, 2, "TKIP-only pairwise in RSN IE, downgrading WPA2-PSK to WPA-PSK");
            profile->authmode = WIFI_AUTH_WPA_PSK;
        } else if (profile->authmode == WIFI_AUTH_WPA2_ENTERPRISE) {
            wifi_log(1, 32, 2, "TKIP-only pairwise in RSN IE, downgrading WPA2-Enterprise to WPA-Enterprise");
            profile->authmode = WIFI_AUTH_WPA_ENTERPRISE;
        }
    }

    threshold = g_ic.transition_disable[1];
    if (threshold == 0)
        return 1;

    if (load_le32((const uint8_t *)&g_ic.wpa2_cb) && (akm == AKM_8021X || !(caps & RSN_CAP_MFPR))) {
        wifi_log(1, 4, 4, "Received WPA3-Enterprise disable transition bit, required authmode is greater than WPA2");
        g_authmode_threshold_failure = 1;
        return 0;
    }
    if (profile->authmode == WIFI_AUTH_WPA3_PSK ||
        profile->authmode == WIFI_AUTH_WPA2_WPA3_PSK)
        return (int)threshold;

    wifi_log(1, 4, 4, "Received WPA3-Personal disable transition bit, required authmode is greater than WPA2");
    g_authmode_threshold_failure = 1;
    return 0;

missing_pmf:
    wifi_log(1, 32, 3, "AP not PMF Capable when STA requires, reject profile");

incompatible:
    profile->incompatible = 1;
    return 0;
}
