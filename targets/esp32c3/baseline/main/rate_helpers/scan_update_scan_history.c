/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "net80211/scan.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/*
 * Remember the channel an SSID was found on (struct net80211_scan_history).
 * A known SSID is refreshed; otherwise a free slot, or else the oldest
 * entry, is replaced. Byte offsets keep the retail address arithmetic so
 * the body compiles to the same code.
 */
int scan_update_scan_history(const char *ssid, uint8_t channel,
                             uint32_t length, uint8_t info)
{
    enum {
        HISTORY_BASE = offsetof(struct net80211_scan, history),
        ENTRY_SIZE = sizeof(struct net80211_scan_history),
        ENTRY_AGE = offsetof(struct net80211_scan_history, age),
        ENTRY_CHANNEL = offsetof(struct net80211_scan_history, channel),
        ENTRY_INFO = offsetof(struct net80211_scan_history, reserved_23),
    };

    uint8_t slot = 0;
    uint8_t oldest_age = 0;
    int matched = 0;
    uint8_t *scan;
    uint8_t count;
    uint8_t *entry;

    if (ssid == NULL || (g_scan->ss_state & NET80211_SCAN_SS_RUNNING) == 0)
        return 0;

    if (length > 31) {
        wifi_log(1, 8, 5, "len=%d invalid, discard add ssid=%s, channel=%d",
                 (unsigned)length, ssid, (unsigned)channel);
        return 0;
    }

    for (uint8_t i = 0;; ++i) {
        scan = (uint8_t *)g_scan;
        count = g_scan->history_num;
        if (i >= count)
            break;

        entry = scan + HISTORY_BASE + ENTRY_SIZE * i;
        uint8_t age = (uint8_t)(entry[ENTRY_AGE] + 1u);
        entry[ENTRY_AGE] = age;

        if (strncmp(ssid, (const char *)entry, 32) == 0) {
            entry[ENTRY_AGE] = 0;
            entry[ENTRY_CHANNEL] = channel;
            entry[ENTRY_INFO] = info;
            wifi_log(1, 8, 5, "update scan history ssid=%s, channel=%d",
                     ssid, (unsigned)channel);
            matched = 1;
        } else if (!matched && age > oldest_age) {
            oldest_age = age;
            slot = i;
        }
    }

    if (matched)
        return 1;

    if (count < NET80211_SCAN_HISTORY_SLOTS) {
        wifi_log(1, 8, 5, "scan histroy table is not full yet, add");
        slot = g_scan->history_num;
        g_scan->history_num = (uint8_t)(slot + 1u);
    }

    entry = (uint8_t *)g_scan + HISTORY_BASE + ENTRY_SIZE * slot;
    memcpy(entry, ssid, length);

    entry = (uint8_t *)g_scan + HISTORY_BASE + ENTRY_SIZE * slot;
    /* Retail terminates at length + 1, leaving entry[length] as it was. */
    entry[length + 1u] = 0;
    entry[ENTRY_CHANNEL] = channel;
    entry[ENTRY_AGE] = 0;
    entry[ENTRY_INFO] = info;
    wifi_log(1, 8, 5, "add ssid=%s, chan=%d to scan history",
             ssid, (unsigned)channel);
    return 1;
}
