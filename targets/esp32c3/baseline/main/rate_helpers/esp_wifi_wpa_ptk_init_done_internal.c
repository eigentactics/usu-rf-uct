/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/wifi_defs.h"

extern uint8_t *cnx_node_search(uint8_t *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_event_post(uint32_t, void *, uint32_t);

/* Preserve the external memcpy call even when compiler builtins are enabled. */
extern void *event_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

int esp_wifi_wpa_ptk_init_done_internal(uint8_t *addr)
{
    uint8_t *node = cnx_node_search(addr);
    if (node == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_supplicant.c", 480);
        for (;;) {
        }
    }

    uint8_t event[sizeof(struct wifi_event_ap_staconnected)];
    event[offsetof(struct wifi_event_ap_staconnected, is_mesh_child)] =
        *(const volatile alias_u32 *)(NET80211_IC_BYTES +
                                      NET80211_IC_OFFSET(mesh_enabled)) != 0
                   ? *(const volatile uint8_t *)(
                         node + offsetof(struct net80211_node, is_mesh))
                   : 0;

    volatile alias_u32 *flags = (volatile alias_u32 *)(
        node + offsetof(struct net80211_node, flags));
    *flags = (*flags & ~NET80211_NODE_F_ASSOC_PENDING) |
             NET80211_NODE_F_CONNECTED;

    event_memcpy(event + offsetof(struct wifi_event_ap_staconnected, mac),
                 node + offsetof(struct net80211_node, macaddr),
                 sizeof(((struct wifi_event_ap_staconnected *)0)->mac));
    event[offsetof(struct wifi_event_ap_staconnected, aid)] =
        (uint8_t)*(const volatile alias_u16 *)(
            node + offsetof(struct net80211_node, associd));
    wifi_event_post(NET80211_WIFI_EVENT_AP_STACONNECTED, event, sizeof event);

    *(volatile uint8_t *)(node +
                          offsetof(struct net80211_node, security_protocol)) = 0;
    return 1;
}
