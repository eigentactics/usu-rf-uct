/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/scan.h"

/*
 * Set probe SSID slot index to mode (NET80211_SCAN_PROBE_*); a specific SSID
 * is copied into the slot.
 *
 * Retail accepts index 0..2 although the structure has two slots (callers
 * in wl_cnx.o only use 0 and 1). Index 2 would overlay probe_ssid_mode[],
 * probe_index, des_chan and bssid; the reconstruction keeps that behaviour.
 */
void scan_add_probe_ssid(uint32_t index, const uint8_t *ssid,
                         uint32_t length, uint8_t mode)
{
    if (index > 2u)
        return;

    if (mode == NET80211_SCAN_PROBE_SPECIFIC) {
        if (ssid == NULL || length > 32u)
            return;

        struct net80211_scan *scan = g_scan;
        scan->probe_ssid[index].len = length;

        /* Preserve both library calls, even when length is zero. */
        void *(*volatile clear_bytes)(void *, int, size_t) = memset;
        void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;

        clear_bytes(scan->probe_ssid[index].ssid, 0, 32u);
        copy_bytes(g_scan->probe_ssid[index].ssid, ssid, length);
    }

    g_scan->probe_ssid_mode[index] = mode;
}
