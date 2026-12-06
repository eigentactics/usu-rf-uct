/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/scan.h"
#include "net80211/vap.h"

/* g_wifi_nvs->sta_apinfo: saved APs, 140 bytes each, sta_apsw[0] of them. */
#define NVS_APINFO_SIZE     140
#define NVS_APINFO_SSID     4    /* 32 bytes, used when the leading word is not 0 or -1 */
#define NVS_APINFO_CHANNEL  139

#define HISTORY_SSID    offsetof(struct net80211_scan, history)
#define HISTORY_CHANNEL (offsetof(struct net80211_scan, history) + \
                         offsetof(struct net80211_scan_history, channel))

extern uint8_t *chm_get_home_channel(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint8_t *sta_get_owe_data(void);
extern int scan_owe_pref_chan(void);

typedef uint32_t scan_u32_slot __attribute__((__may_alias__));

/*
 * Pick the channel to scan first for ssid: the joined AP's channel for the
 * configured SSID, then scan history, then the saved NVS AP list (or its OWE
 * transition channel), else channel 1.
 */
uint8_t scan_prefer_chan(const char *ssid)
{
    _Alignas(uint32_t) char saved_ssid[33];
    void *(*volatile call_memset)(void *, int, size_t) = memset;
    void *(*volatile call_memcpy)(void *, const void *, size_t) = memcpy;
    size_t (*volatile call_strlen)(const char *) = strlen;
    int (*volatile call_strncmp)(const char *, const char *, size_t) = strncmp;

    struct net80211_vap *sta = (struct net80211_vap *)(void *)g_ic.sta_vif;
    uint8_t *home = chm_get_home_channel();
    struct wifi_nvs *nvs = g_wifi_nvs;

    saved_ssid[0] = saved_ssid[1] = saved_ssid[2] = saved_ssid[3] = 0;
    call_memset(saved_ssid + 4, 0, 29);

    if (ssid == NULL) {
        wifi_log(1, 8, 5, "ssid %p is NULL", 0);
        return home[0];
    }

    if (sta != NULL) {
        struct net80211_node *bss = sta->bss;
        if (bss != NULL &&
            call_strncmp(ssid, (const char *)(nvs->sta_ssid + 4), 32) == 0) {
            wifi_log(1, 8, 5, "ssid=%s mathch eap, scan %d channel firstly",
                     ssid, (unsigned)bss->chan[0]);
            return sta->bss->chan[0];
        }
    }

    for (uint8_t i = 0; ; ++i) {
        uint8_t *scan = (uint8_t *)g_scan;
        if (i >= g_scan->history_num)
            break;

        /* Byte offsets keep the retail address arithmetic (identical codegen). */
        size_t offset = (size_t)i * sizeof(struct net80211_scan_history);
        wifi_log(1, 8, 5, "history=%d, ssid=%s, channel=%d",
                 (unsigned)i, (const char *)(scan + offset + HISTORY_SSID),
                 (unsigned)scan[offset + HISTORY_CHANNEL]);

        scan = (uint8_t *)g_scan;
        const char *entry_ssid = (const char *)(scan + offset + HISTORY_SSID);
        size_t len = call_strlen(entry_ssid);
        if (call_strncmp(ssid, entry_ssid, len) == 0) {
            wifi_log(1, 8, 5, "ssid=%s match history %d, channel=%d",
                     ssid, (unsigned)i, (unsigned)scan[offset + HISTORY_CHANNEL]);
            return ((uint8_t *)g_scan)[offset + HISTORY_CHANNEL];
        }
    }

    for (uint8_t i = 0; i < nvs->sta_apsw[0]; ++i) {
        uint8_t *entry = (uint8_t *)nvs + offsetof(struct wifi_nvs, sta_apinfo) +
                         (size_t)i * NVS_APINFO_SIZE;
        call_memset(saved_ssid, 0, sizeof saved_ssid);

        uint32_t kind = *(const scan_u32_slot *)entry;
        if (kind + UINT32_C(1) > UINT32_C(1))
            call_memcpy(saved_ssid, entry + NVS_APINFO_SSID, 32);

        wifi_log(1, 8, 5, "nvs=%d, ssid=%s, channel=%d",
                 (unsigned)i, (const char *)(entry + NVS_APINFO_SSID),
                 (unsigned)entry[NVS_APINFO_CHANNEL]);

        size_t len = call_strlen(saved_ssid);
        if (call_strncmp(ssid, saved_ssid, len) != 0)
            continue;

        wifi_log(1, 8, 5, "ssid=%s match nvs %d, channel=%d",
                 ssid, (unsigned)i, (unsigned)entry[NVS_APINFO_CHANNEL]);

        const struct wifi_nvs *current_nvs = g_wifi_nvs;
        uint8_t channel = entry[NVS_APINFO_CHANNEL];
        if (current_nvs->sta_owe != 0 && g_scan->probe_ssid_mode[1] == NET80211_SCAN_PROBE_NONE) {
            struct wifi_owe_transition_data *owe =
                (struct wifi_owe_transition_data *)(void *)sta_get_owe_data();
            if (owe != NULL) {
                _Alignas(uint32_t) char owe_ssid[33];
                owe_ssid[0] = owe_ssid[1] = owe_ssid[2] = owe_ssid[3] = 0;
                call_memset(owe_ssid + 4, 0, 29);
                call_memcpy(owe_ssid, owe->open_ssid, 32);

                size_t owe_len = call_strlen(owe_ssid);
                if (owe_len == call_strlen(saved_ssid) &&
                    call_strncmp(owe_ssid, saved_ssid, owe_len) == 0) {
                    uint8_t owe_channel = owe->open_channel;
                    if (scan_owe_pref_chan() != 0) {
                        channel = owe_channel;
                        g_ic.scan_flags |=
                            NET80211_IC_SCAN_F_PREFERRED_OWE_CHANNEL;
                    }
                }
            }
        }
        return channel;
    }

    wifi_log(1, 8, 5, "ssid=%s no mathch, scan 1 firstly", ssid);
    return 1;
}
