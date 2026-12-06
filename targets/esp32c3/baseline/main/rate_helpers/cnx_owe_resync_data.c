/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/scan.h"

extern uint8_t cnx_owe_resync_ic_bytes[] __asm__("g_ic");
extern void **g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern uint8_t *sta_get_owe_data(void);
extern void wifi_log(int, int, int, const char *, ...);

/* Keep these as external calls even when their sizes are constant. */
extern int owe_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *owe_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *owe_memset(void *, int, size_t) __asm__("memset");

typedef uint8_t *owe_link_t __attribute__((__may_alias__));
typedef uint32_t owe_word_t __attribute__((__may_alias__));
typedef void (*owe_lock_fn)(void *);

#define OWE_MAC_FMT "%02x:%02x:%02x:%02x:%02x:%02x"
#define OWE_MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

void cnx_owe_resync_data(uint8_t *bss)
{
    struct wifi_owe_transition_data *owe =
        (struct wifi_owe_transition_data *)(void *)sta_get_owe_data();

    if (bss[offsetof(struct net80211_node, owe_transition_ssid_len)] == 0) {
        wifi_log(1, 4, 2, "owe half " OWE_MAC_FMT " has no cached ssid, owe_data left alone",
                 OWE_MAC_ARGS(
                     bss + offsetof(struct net80211_node, macaddr)));
        return;
    }

    ((owe_lock_fn)g_osi_funcs_p[84 / 4])(g_wifi_global_lock);

    uint8_t *peer = *(owe_link_t *)(
        cnx_owe_resync_ic_bytes +
        offsetof(struct ieee80211com, scan_ap_list.first));
    while (peer != NULL) {
        if (owe_memcmp(peer + offsetof(struct net80211_scan_bss, bssid),
                       bss + offsetof(struct net80211_node,
                                      owe_transition_bssid),
                       6) == 0)
            break;
        peer = *(owe_link_t *)peer;
    }

    if (peer == NULL) {
        ((owe_lock_fn)g_osi_funcs_p[88 / 4])(g_wifi_global_lock);
        wifi_log(1, 4, 2, "owe half " OWE_MAC_FMT " has no open half " OWE_MAC_FMT " in the scan queue, owe_data stale",
                 OWE_MAC_ARGS(
                     bss + offsetof(struct net80211_node, macaddr)),
                 OWE_MAC_ARGS(
                     bss + offsetof(struct net80211_node,
                                    owe_transition_bssid)));
        return;
    }

    owe_memcpy(owe->open_bssid,
               bss + offsetof(struct net80211_node, macaddr), 6);
    owe->open_channel = bss[offsetof(struct net80211_node, chan)];

    uint32_t len =
        bss[offsetof(struct net80211_node, owe_transition_ssid_len)];
    if (len > 32)
        len = 32;
    *(owe_word_t *)&owe->owe_ssid_len = len;
    void *ssid = owe_memset(owe->owe_ssid, 0, 32);
    owe_memcpy(ssid,
               bss + offsetof(struct net80211_node, owe_transition_ssid),
               len);

    owe_memcpy(owe->owe_bssid,
               peer + offsetof(struct net80211_scan_bss, bssid), 6);
    owe->owe_channel = peer[offsetof(struct net80211_scan_bss, primary)];

    len = peer[offsetof(struct net80211_scan_bss, ssid_len)];
    if (len > 32)
        len = 32;
    *(owe_word_t *)&owe->open_ssid_len = len;
    owe_memset(owe->open_ssid, 0, 32);
    owe_memcpy(owe->open_ssid,
               peer + offsetof(struct net80211_scan_bss, ssid), len);

    ((owe_lock_fn)g_osi_funcs_p[88 / 4])(g_wifi_global_lock);
}
