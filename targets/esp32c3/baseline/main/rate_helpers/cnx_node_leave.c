/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern void **g_osi_funcs_p;

extern void wifi_log(int, int, int, const char *, ...);
extern void hostap_del_mac_info_from_list(const uint8_t *, int);
extern void wifi_event_post(uint32_t, void *, uint32_t);
extern void ieee80211_set_tim(void *, int);
extern void ic_set_sta(uint8_t, void *);
extern void ieee80211_update_channel(void *);
extern void ftm_responder_on_peer_leave(const uint8_t *);
extern void cnx_node_remove(void *);

/* Preserve the out-of-line memcpy calls used to build the event payload. */
extern void *copy_event_mac(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*timer_fn)(void *);

static inline uint16_t load16(const uint8_t *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t load32(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static inline void store16(uint8_t *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static inline void store32(uint8_t *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static inline void stop_timer(void *timer)
{
    ((timer_fn)g_osi_funcs_p[228 / 4])(timer);
    ((timer_fn)g_osi_funcs_p[232 / 4])(timer);
}

struct leave_event {
    uint8_t mac[6];
    uint8_t aid;
    uint8_t flag;
    uint16_t reason;
};

_Static_assert(sizeof(struct leave_event) == 10, "unexpected event layout");

void cnx_node_leave(struct net80211_node *node)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *owner =
        node ? (uint8_t *)(uintptr_t)load32(
                   node_bytes + offsetof(struct net80211_node, vap))
             : NULL;
    if (owner == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n", "wl_cnx.c", 3045);
        for (;;) {
        }
    }

    stop_timer(node_bytes + offsetof(struct net80211_node, inact_timer));
    if (load32(owner + offsetof(struct net80211_vap, nodes)) ==
        (uintptr_t)node)
        return;

    uint8_t *mac = node_bytes + offsetof(struct net80211_node, macaddr);
    hostap_del_mac_info_from_list(mac, 2);
    hostap_del_mac_info_from_list(mac, 3);
    hostap_del_mac_info_from_list(mac, 0);

    if (node->pmf_enabled != 0) {
        stop_timer(node_bytes +
                   offsetof(struct net80211_node, sa_query_retry_timer));
        stop_timer(node_bytes +
                   offsetof(struct net80211_node, sa_query_timeout_timer));
    }

    unsigned log_aid =
        load16(node_bytes + offsetof(struct net80211_node, associd)) & 0x3fffu;
    if (log_aid != 0) {
        wifi_log(1, 4, 3,
                 "station: %02x:%02x:%02x:%02x:%02x:%02x leave, AID = %d, reason = %d, bss_flags is %d, bss:%p",
                 (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
                 (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5],
                 log_aid,
                 (unsigned)load16(node_bytes +
                                  offsetof(struct net80211_node,
                                           leave_reason)),
                 (unsigned)load32(node_bytes +
                                  offsetof(struct net80211_node, flags)),
                 (void *)node);
    } else {
        wifi_log(1, 4, 3,
                 "removing station <%02x:%02x:%02x:%02x:%02x:%02x> after unsuccessful auth/assoc, AID = %d",
                 (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
                 (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5],
                 0u);
    }

    struct leave_event event;
    if (load32(NET80211_IC_BYTES + NET80211_IC_OFFSET(mesh_enabled)) != 0) {
        if (node->is_mesh != 0) {
            copy_event_mac(event.mac, mac, 6);
            event.aid = (uint8_t)load16(
                node_bytes + offsetof(struct net80211_node, associd));
            event.flag = 1;
            uint16_t reason =
                load16(node_bytes +
                       offsetof(struct net80211_node, leave_reason));
            event.reason = reason != 0 ? reason : 1;
            wifi_event_post(15, &event, sizeof(event));
        } else {
            struct net80211_node *bss =
                (struct net80211_node *)(uintptr_t)load32(
                    owner + offsetof(struct net80211_vap, nodes));
            bss->non_mesh_connections =
                (uint8_t)(bss->non_mesh_connections + 1u);
        }
    }

    if ((load32(node_bytes + offsetof(struct net80211_node, flags)) &
         NET80211_NODE_F_CONNECTED) != 0) {
        uint16_t aid =
            load16(node_bytes + offsetof(struct net80211_node, associd));
        if (aid == 0)
            goto remove_node;

        if (load32(NET80211_IC_BYTES + NET80211_IC_OFFSET(mesh_enabled)) == 0 ||
            node->is_mesh == 0) {
            copy_event_mac(event.mac, mac, 6);
            event.aid = (uint8_t)aid;
            event.flag = 0;
            uint16_t reason =
                load16(node_bytes +
                       offsetof(struct net80211_node, leave_reason));
            event.reason = reason != 0 ? reason : 1;
            wifi_event_post(15, &event, sizeof(event));
        }
    }

    if ((load32(node_bytes + offsetof(struct net80211_node, flags)) &
         NET80211_NODE_F_PWR_MGT) != 0)
        ieee80211_set_tim(node, 0);

    ic_set_sta(0, node);
    uint32_t aid_bit =
        UINT32_C(1) <<
        (load16(node_bytes + offsetof(struct net80211_node, associd)) & 31u);
    store16(NET80211_IC_BYTES + NET80211_IC_OFFSET(aid_bitmap),
            (uint16_t)(load16(NET80211_IC_BYTES +
                              NET80211_IC_OFFSET(aid_bitmap)) &
                       ~aid_bit));

    uint32_t bss_addr =
        load32(owner + offsetof(struct net80211_vap, nodes));
    store16(node_bytes + offsetof(struct net80211_node, associd), 0);
    if (bss_addr != (uintptr_t)node)
        store32(node_bytes + offsetof(struct net80211_node, flags),
                load32(node_bytes + offsetof(struct net80211_node, flags)) &
                    ~NET80211_NODE_F_CONNECTED);

    ieee80211_update_channel(NULL);

remove_node:
    ftm_responder_on_peer_leave(mac);
    cnx_node_remove(node);
}
