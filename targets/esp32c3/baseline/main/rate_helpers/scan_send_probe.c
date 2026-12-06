/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/scan.h"
#include "net80211/vap.h"

extern const uint8_t ieee80211_ethbroadcast[6];

extern int wifi_get_macaddr(uint32_t, uint8_t *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int ieee80211_send_probereq(void *, const uint8_t *, const uint8_t *,
                                   const uint8_t *, const uint8_t *, uint8_t,
                                   uint32_t, uint32_t);

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load_u32(p);
}

int scan_send_probe(void)
{
    uint8_t mac[6];
    uint8_t *scan;
    uint8_t index;
    uint8_t mode;
    const uint8_t *peer;
    int result;

    result = wifi_get_macaddr(0, mac);
    scan = (uint8_t *)g_scan;

    for (;;) {
        index = scan[offsetof(struct net80211_scan, probe_index)];
        if (index > 1)
            return result;

        mode = scan[offsetof(struct net80211_scan, probe_ssid_mode) + index];
        if (mode != 0)
            break;

        scan[offsetof(struct net80211_scan, probe_index)] =
            (uint8_t)(index + 1);
    }

    peer = scan[offsetof(struct net80211_scan, bssid_set)]
        ? scan + offsetof(struct net80211_scan, bssid)
        : ieee80211_ethbroadcast;

    if (mode == 2) {
        wifi_log(1, 8, 5, "scan any ssid");
        result = ieee80211_send_probereq(
            load_ptr(load_ptr((uint8_t *)&g_ic +
                     offsetof(struct ieee80211com, sta_vif)) +
                     offsetof(struct net80211_vap, bcast_node)),
            mac, peer, peer, NULL, 0, 1, 0);

        if (load_u32((uint8_t *)&g_ic +
                     offsetof(struct ieee80211com, vnd_lora_ie)) != 0) {
            result = ieee80211_send_probereq(
                load_ptr(load_ptr((uint8_t *)&g_ic +
                         offsetof(struct ieee80211com, sta_vif)) +
                         offsetof(struct net80211_vap, bcast_node)),
                mac, peer, peer, NULL, 0, 1, 1);
        }
    } else if (mode == 1) {
        const uint8_t *entry = scan + sizeof(struct net80211_scan_probe_ssid) * index;
        const uint8_t *ssid = entry +
            offsetof(struct net80211_scan, probe_ssid) +
            offsetof(struct net80211_scan_probe_ssid, ssid);

        if (load_u32(entry + offsetof(struct net80211_scan, probe_ssid) +
                     offsetof(struct net80211_scan_probe_ssid, len)) != 0) {
            uint8_t *iface;
            uint8_t len;

            wifi_log(1, 8, 5, "scan specific ssid=%s",
                     (void *)ssid);
            iface = load_ptr((uint8_t *)&g_ic +
                             offsetof(struct ieee80211com, sta_vif));
            len = entry[offsetof(struct net80211_scan, probe_ssid) +
                        offsetof(struct net80211_scan_probe_ssid, len)];
            result = ieee80211_send_probereq(
                load_ptr(iface + offsetof(struct net80211_vap, bcast_node)),
                mac, peer, peer, ssid, len, 1, 0);

            if (load_u32((uint8_t *)&g_ic +
                         offsetof(struct ieee80211com, vnd_lora_ie)) != 0) {
                wifi_log(1, 8, 5, "scan specific ssid=%s via LR",
                         (void *)ssid);
                iface = load_ptr((uint8_t *)&g_ic +
                                 offsetof(struct ieee80211com, sta_vif));
                len = entry[offsetof(struct net80211_scan, probe_ssid) +
                            offsetof(struct net80211_scan_probe_ssid, len)];
                result = ieee80211_send_probereq(
                    load_ptr(iface + offsetof(struct net80211_vap, bcast_node)),
                    mac, peer, peer, ssid, len, 1, 1);
            }
        }
    }

    scan = (uint8_t *)g_scan;
    scan[offsetof(struct net80211_scan, probe_index)] =
        (uint8_t)(scan[offsetof(struct net80211_scan, probe_index)] + 1);
    return result;
}
