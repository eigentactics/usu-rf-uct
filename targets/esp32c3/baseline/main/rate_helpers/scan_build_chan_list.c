/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/scan.h"

extern uint8_t *sta_get_owe_data(void);
extern uint32_t chm_get_channel_index(uint8_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/*
 * Kept as an out-of-line helper so the body compiles to the same code: the
 * fixture does not yet discriminate every boundary of this function.
 */
static uint8_t *scan_channel_list(const struct net80211_scan *scan)
{
    uint8_t *list;
    memcpy(&list, &scan->chan_list, sizeof list);
    return list;
}

/* Bit of the flags argument: scan channel first, then the OWE transition channel. */
#define SCAN_CHAN_LIST_PREFER 0x20000u

/* Rebuild the 2.4 GHz scan order 1..14, optionally starting at channel. */
int scan_build_chan_list(uint32_t flags, uint8_t channel)
{
    for (unsigned i = 0; i < 14; ++i)
        scan_channel_list(g_scan)[i] = (uint8_t)(i + 1);

    struct net80211_scan *scan = g_scan;
    scan->nchans = 14;

    if ((flags & SCAN_CHAN_LIST_PREFER) == 0) {
        wifi_log(1, 8, 4, "first chan=%d",
                 (int)scan_channel_list(scan)[0]);
        return 0;
    }

    if (channel <= 14) {
        unsigned i = (uint8_t)(channel - 1);
        while (i != 0) {
            uint8_t *list = scan_channel_list(g_scan);
            list[i] = list[i - 1];
            --i;
        }
        scan_channel_list(g_scan)[0] = channel;
    }

    if ((g_ic.scan_flags & NET80211_IC_SCAN_F_PREFERRED_OWE_CHANNEL) != 0) {
        const struct wifi_owe_transition_data *owe =
            (const struct wifi_owe_transition_data *)(const void *)sta_get_owe_data();
        uint8_t owe_channel = owe->owe_channel;
        if (owe_channel != channel && owe_channel <= 14) {
            uint32_t i = chm_get_channel_index(owe_channel);
            if (i != 255) {
                if (owe_channel < channel)
                    i = (uint8_t)(i + 1u);

                while (i > 1) {
                    uint8_t *list = scan_channel_list(g_scan);
                    list[i] = list[i - 1];
                    --i;
                }
                scan_channel_list(g_scan)[1] = owe_channel;
            }
        }
    }

    wifi_log(1, 8, 4, "first chan=%d",
             (int)scan_channel_list(g_scan)[0]);
    return 0;
}
