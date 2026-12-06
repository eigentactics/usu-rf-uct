/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

extern int ieee80211_mt_key_is_mask(int, int);

int mt_get_key_idx_constprop_0(uint8_t *) __asm__("mt_get_key_idx.constprop.0");

/* First hardware key index, from 24 down, free on both interfaces. */
int mt_get_key_idx_constprop_0(uint8_t *unused)
{
    static const char tag[] = ESPNOW_TAG;
    static const char format[] = "E (%d) %s: hw key full\n";

    (void)unused;

    for (int idx = 24; idx >= 0; --idx) {
        if (ieee80211_mt_key_is_mask(0, idx) == 0 &&
            ieee80211_mt_key_is_mask(1, idx) == 0)
            return idx;
    }

    struct wifi_osi_funcs *osi = g_osi_funcs_p;
    if (osi) {
        void (*log_write)(unsigned int, const char *, const char *, ...) = osi->_log_write;
        if (log_write) {
            uint32_t (*log_timestamp)(void) = osi->_log_timestamp;
            uint32_t timestamp = log_timestamp();
            log_write(1, tag, format, timestamp, tag);
        }
    }

    return 65535;
}
