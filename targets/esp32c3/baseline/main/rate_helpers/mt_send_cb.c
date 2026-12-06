/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"
#include "net80211/ebuf.h"

extern void ieee80211_get_tx_info_from_eb(struct net80211_ebuf *eb,
                                          struct esp_now_send_info *info);

/* Use an alias so the compiler retains the external memset call. */
extern void *mt_memset(void *, int, size_t) __asm__("memset");

/* The tag and the two formats in one array, at offsets 0, 8 and 48. */
static const char mt_send_log_strings[] =
    ESPNOW_TAG "\0\0"
    "I (%d) %s: espnow send cb eb is null\n\0\0\0"
    "I (%d) %s: espnow send cb eb desc is null\n";

/* pp TX-done callback (pp_register_tx_cb type 7). */
void mt_send_cb(struct net80211_ebuf *eb, uint32_t unused)
{
    struct esp_now_send_info info;

    (void)unused;
    mt_memset(&info, 0, sizeof info);

    if (g_mt.send_cb == NULL)
        return;

    if (eb != NULL && eb->txdesc != NULL) {
        ieee80211_get_tx_info_from_eb(eb, &info);
        mt_send_cb_t callback = g_mt.send_cb;
        callback(&info, info.tx_status);
        return;
    }

    struct wifi_osi_funcs *osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    void (*log)(unsigned int, const char *, const char *, ...) = osi->_log_write;
    if (log == NULL)
        return;

    unsigned timestamp = osi->_log_timestamp();
    log(3, mt_send_log_strings,
        mt_send_log_strings + (eb == NULL ? 8 : 48),
        timestamp, mt_send_log_strings);
}
