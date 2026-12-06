/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/frame.h"
#include "net80211/node.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

/*
 * The disassembly gives the log argument lists but not the contents of
 * .LANCHOR32, .LANCHOR33, or .LANCHOR34. The three formats below are
 * substitutes; byte-for-byte log output requires the original literals.
 */

extern const uint8_t *g_osi_funcs_p;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint8_t *cnx_node_search(const uint8_t *);

/* The retail call site passes the source MAC in a0. */
extern uint8_t *retail_node_alloc(const uint8_t *) __asm__("cnx_node_alloc");

/* Keep the two explicit memcpy calls as external calls. */
extern void *retail_memcpy(void *, const void *, size_t) __asm__("memcpy");

extern void ieee80211_send_deauth_no_bss(void *, const uint8_t *, uint32_t);
extern void wifi_event_post(uint32_t, void *, uint32_t);
extern int hostap_query_mac_in_list(const uint8_t *, uint32_t);
extern int hostap_add_in_mac_list(const uint8_t *, uint32_t);
extern int hostap_del_mac_info_from_list(const uint8_t *, uint32_t);
extern int ieee80211_send_mgmt(void *, uint32_t, uint32_t);
extern void pwrsave_flushq(void *, uint32_t);
extern void ieee80211_psq_init(void *, uint32_t);
extern void hostap_handle_timer(void *);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*osi_unary_fn)(void *);
typedef void (*osi_setfn_fn)(void *, void *, void *);
typedef void (*osi_arm_fn)(void *, uint32_t, int);

static uint32_t load32(const void *p)
{
    return *(const alias_u32 *)p;
}

static void store32(void *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static void *load_ptr(const void *p)
{
    return (void *)(uintptr_t)load32(p);
}

static uintptr_t osi_slot(size_t offset)
{
    return (uintptr_t)load32(g_osi_funcs_p + offset);
}

void hostap_auth_open(uint8_t *peer, uint8_t *frame, uint32_t arg2,
                      uint32_t arg3, uint32_t sequence)
{
    uint8_t *context;
    uint8_t *node;
    const uint8_t *mac;
    uint8_t peer_value;
    void *timer;

    (void)arg2;
    (void)arg3;

    if (peer == NULL ||
        (context = load_ptr(peer +
                            offsetof(struct net80211_node, vap))) == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_hostap.c", 1700);
        for (;;) {
        }
    }

    peer_value = peer[offsetof(struct net80211_node, is_mesh)];
    if (context[offsetof(struct net80211_vap, dot11_authmode)] ==
        NET80211_DOT11_AUTH_SHARED) {
        void *pending =
            load_ptr(context + offsetof(struct net80211_vap, challenge));
        if (pending != NULL) {
            ((osi_unary_fn)osi_slot(176))(pending);
            store32(context + offsetof(struct net80211_vap, challenge), 0);
        }
        return;
    }

    if (sequence != 1)
        return;

    mac = frame + offsetof(struct net80211_frame, addr2);
    node = cnx_node_search(mac);
    if (node == NULL) {
        node = retail_node_alloc(mac);
        if (node == NULL) {
            wifi_log(1, 4, 3, "max connection, deauth!");
            ieee80211_send_deauth_no_bss(
                load_ptr(context + offsetof(struct net80211_vap, nodes)),
                mac, 5);
            return;
        }
    } else {
        if ((load32(node + offsetof(struct net80211_node, flags)) &
             NET80211_NODE_F_CONNECTED) != 0) {
            struct wifi_event_ap_stadisconnected event;

            retail_memcpy(event.mac,
                          node + offsetof(struct net80211_node, macaddr), 6);
            event.aid = (uint8_t)*(const alias_u16 *)(
                node + offsetof(struct net80211_node, associd));
            /* Retail leaves event.is_mesh_child unwritten. */
            event.reason = 2;
            wifi_event_post(NET80211_WIFI_EVENT_AP_STADISCONNECTED,
                            &event, sizeof event);
        }
        store32(node + offsetof(struct net80211_node, flags),
                load32(node + offsetof(struct net80211_node, flags)) &
                    ~NET80211_NODE_F_ASSOC_PENDING);
    }

    node[offsetof(struct net80211_node, is_mesh)] = peer_value;
    if (hostap_query_mac_in_list(mac, 2) != 0) {
        wifi_log(1, 4, 4,
                 "auth frame already sent to %02x:%02x:%02x:%02x:%02x:%02x",
                 (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
                 (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5]);
    } else {
        int add_result = hostap_add_in_mac_list(mac, 2);
        if (ieee80211_send_mgmt(node, 176, 2) != 0 && add_result == 0)
            (void)hostap_del_mac_info_from_list(mac, 2);
    }

    node[offsetof(struct net80211_node, auth_pending)] = 1;
    store32(node + offsetof(struct net80211_node, last_rx_time),
            *(volatile uint32_t *)(uintptr_t)0x60035000u);
    retail_memcpy(node + offsetof(struct net80211_node, macaddr), mac, 6);
    pwrsave_flushq(node, 1);
    ieee80211_psq_init(node + offsetof(struct net80211_node, psq), 0);

    timer = node + offsetof(struct net80211_node, inact_timer);
    ((osi_unary_fn)osi_slot(228))(timer);
    ((osi_unary_fn)osi_slot(232))(timer);
    ((osi_setfn_fn)osi_slot(236))(timer, (void *)hostap_handle_timer, node);
    ((osi_arm_fn)osi_slot(224))(timer, 2000, 1);

    store32(node + offsetof(struct net80211_node, flags),
            load32(node + offsetof(struct net80211_node, flags)) |
                UINT32_C(0x00020020));
}
