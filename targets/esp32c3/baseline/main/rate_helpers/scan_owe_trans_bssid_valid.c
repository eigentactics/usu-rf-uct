/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int scan_owe_trans_bssid_valid(const uint8_t *bssid, const uint8_t *other_bssid)
{
    const unsigned first = bssid[0];

    if (first == 0 && bssid[1] == 0 && bssid[2] == 0 &&
        bssid[3] == 0 && bssid[4] == 0 && bssid[5] == 0) {
        wifi_log(1, 8, 4, "OWE trans IE carries null bssid, not treated as OWE transition beacon");
        return 0;
    }

    if (first & 1u) {
        wifi_log(1, 8, 4,
                 "OWE trans IE carries group addressed bssid %02x:%02x:%02x:%02x:%02x:%02x, not treated as OWE transition beacon",
                 first, (unsigned)bssid[1], (unsigned)bssid[2],
                 (unsigned)bssid[3], (unsigned)bssid[4], (unsigned)bssid[5]);
        return 0;
    }

    /* Keep the external memcmp call rather than an inlined comparison. */
    int (*volatile compare)(const void *, const void *, size_t) = memcmp;
    if (compare(bssid, other_bssid, 6) != 0)
        return 1;

    wifi_log(1, 8, 4,
             "OWE trans IE points to its own bssid %02x:%02x:%02x:%02x:%02x:%02x, not treated as OWE transition beacon",
             first, (unsigned)bssid[1], (unsigned)bssid[2],
             (unsigned)bssid[3], (unsigned)bssid[4], (unsigned)bssid[5]);
    return 0;
}
