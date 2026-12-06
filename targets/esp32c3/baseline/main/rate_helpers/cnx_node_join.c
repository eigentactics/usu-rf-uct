/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "net80211/wpa_funcs.h"

/* Unsized byte aliases preserve the retail -Os instruction schedule. */
extern uint8_t cnx_join_ic[] __asm__("g_ic");
extern uint8_t *cnx_join_nvs __asm__("g_wifi_nvs");
extern uint8_t ieee80211_ethbroadcast[6];
extern uint8_t join_deny_flag;

extern void wifi_log(int, int, int, const char *, ...);
extern void ieee80211_send_mgmt(void *, int, int);
extern void cnx_node_leave(void *);
extern void ic_set_sta(uint8_t, void *);
extern void ieee80211_phy_mode_show(void *, char *);
extern void wifi_mesh_event_post(uint32_t, void *, uint32_t);
extern void wifi_event_post(uint32_t, void *, uint32_t);
extern void ieee80211_amsdu_negotiate(void *, uint8_t, uint8_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint16_t load16(const void *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t load32(const void *p)
{
    return *(const alias_u32 *)p;
}

static inline void store16(void *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static inline void store32(void *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static inline uint8_t *load_ptr(const void *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

/*
 * Keep pointer-valued request members that retail builds from raw node words
 * as uint32_t.  This is layout-compatible with wpa_station_join_param and
 * preserves GCC's original RV32 initializer schedule.
 */
struct join_request_exact {
    uint8_t *sm;
    uint8_t *bssid;
    uint8_t *wpa_ie;
    uint32_t rsnxe;
    uint8_t *pmf_enable;
    uint8_t *pairwise_cipher;
    uint32_t rsn_selection_ie;
    uint32_t owe_dhie;
    int subtype;
    uint16_t rsnxe_len;
    uint8_t wpa_ie_len;
    uint8_t owe_dh_len;
};

_Static_assert(sizeof(struct join_request_exact) ==
                   sizeof(struct wpa_station_join_param),
               "join request ABI");

void cnx_node_join(uint8_t *node, int subtype)
{
    typedef int (*join_cb_t)(struct join_request_exact *);
    typedef void (*amsdu_cb_t)(uint32_t, uint8_t *, uint8_t *);

    union {
        uint8_t event[11];
        struct join_request_exact request;
    } scratch;
    uint8_t amsdu_first = 0;
    uint8_t amsdu_second = 0;
    uint8_t *owner;
    uint8_t *node_bytes = node;

    if (node == 0 ||
        (owner = load_ptr(node_bytes +
                          offsetof(struct net80211_node, vap))) == 0) {
        wifi_log(1, 2048, 1, "%s %d\n", "wl_cnx.c", 3203);
        for (;;) {
        }
    }

    wifi_log(1, 4, 4, "bss=%p, resp=%d join", (void *)node, subtype);

    uint8_t *addr =
        node_bytes + offsetof(struct net80211_node, macaddr);
    if (memcmp(addr, ieee80211_ethbroadcast, 6) == 0) {
        ieee80211_send_mgmt(node, subtype,
                            IEEE80211_STATUS_AP_UNABLE_TO_HANDLE);
        wifi_log(1, 4, 3, "max connection!");
        cnx_node_leave(node);
        return;
    }

    unsigned limit =
        cnx_join_nvs[offsetof(struct wifi_nvs, ap_max_conn)];
    unsigned slot;
    for (slot = 1; slot <= limit; ++slot) {
        unsigned offset =
            slot <= NET80211_AP_NODE_SLOTS - 1
                ? offsetof(struct net80211_vap, nodes) + 4 * slot
                : offsetof(struct net80211_vap, nodes_ext) -
                      4 * NET80211_AP_NODE_SLOTS + 4 * slot;
        if (load_ptr(owner + offset) == node_bytes)
            break;
    }

    if (slot > limit)
        goto reject;

    store16(node_bytes + offsetof(struct net80211_node, associd),
            (uint16_t)(0xc000u | slot));
    store16(cnx_join_ic + offsetof(struct ieee80211com, aid_bitmap),
            (uint16_t)(load16(cnx_join_ic +
                              offsetof(struct ieee80211com, aid_bitmap)) |
                       (1u << (slot & 31u))));
    ic_set_sta(1, node);

    char phy_mode[8];
    ieee80211_phy_mode_show(node, phy_mode);

    uint8_t kind =
        node_bytes[offsetof(struct net80211_node, chan) + 1];
    const char *kind_name = kind == 0 ? "20" :
                            kind == 1 ? "40U" : "40D";
    wifi_log(1, 4, 3, "station: %02x:%02x:%02x:%02x:%02x:%02x join, AID=%d, %s, %s",
             (unsigned)addr[0], (unsigned)addr[1], (unsigned)addr[2],
             (unsigned)addr[3], (unsigned)addr[4], (unsigned)addr[5],
             (unsigned)(load16(node_bytes +
                               offsetof(struct net80211_node, associd)) &
                        0x3fffu),
             phy_mode, kind_name);

    join_deny_flag |= 1u;

    if (load32(cnx_join_ic +
               offsetof(struct ieee80211com, mesh_enabled)) != 0) {
        scratch.event[7] =
            node_bytes[offsetof(struct net80211_node, is_mesh)];
        scratch.event[8] = 0;
        memcpy(scratch.event, addr, 6);
        scratch.event[6] = (uint8_t)load16(
            node_bytes + offsetof(struct net80211_node, associd));
        scratch.event[9] =
            node_bytes[offsetof(struct net80211_node, reserved_2f4)];
        scratch.event[10] =
            node_bytes[offsetof(struct net80211_node, reserved_2f4) + 1];
        wifi_mesh_event_post(68, scratch.event, sizeof scratch.event);
    }

    if (cnx_join_nvs[offsetof(struct wifi_nvs, ap_authmode)] <= 1) {
        scratch.event[offsetof(struct wifi_event_ap_staconnected,
                               is_mesh_child)] =
            load32(cnx_join_ic +
                   offsetof(struct ieee80211com, mesh_enabled)) != 0
                ? node_bytes[offsetof(struct net80211_node, is_mesh)]
                : 0;
        memcpy(scratch.event +
                   offsetof(struct wifi_event_ap_staconnected, mac),
               addr, sizeof(((struct wifi_event_ap_staconnected *)0)->mac));
        scratch.event[offsetof(struct wifi_event_ap_staconnected, aid)] =
            (uint8_t)load16(
            node_bytes + offsetof(struct net80211_node, associd));
        wifi_event_post(NET80211_WIFI_EVENT_AP_STACONNECTED, scratch.event,
                        sizeof(struct wifi_event_ap_staconnected));
    }

    if (join_deny_flag & 2u) {
        join_deny_flag = 0;
        goto reject;
    }

    uint32_t flags =
        load32(node_bytes + offsetof(struct net80211_node, flags));
    store32(node_bytes + offsetof(struct net80211_node, flags),
            owner[offsetof(struct net80211_vap, dot11_authmode)] ==
                    NET80211_DOT11_AUTH_8021X
                ? flags &
                      ~(NET80211_NODE_F_CONNECTED | NET80211_NODE_F_PWR_MGT)
                : flags | NET80211_NODE_F_CONNECTED);

    if (load32(owner + offsetof(struct net80211_vap, hostap_priv)) != 0) {
        scratch.request = (struct join_request_exact){
            .sm = node_bytes + offsetof(struct net80211_node, wpa_sm),
            .bssid = addr,
            .wpa_ie = node_bytes + offsetof(struct net80211_node, wpa_ie),
            .rsnxe = load32(node_bytes +
                            offsetof(struct net80211_node,
                                     assoc_rsnxe_ie)),
            .pmf_enable = node_bytes +
                          offsetof(struct net80211_node, pmf_enabled),
            .pairwise_cipher =
                node_bytes +
                offsetof(struct net80211_node, pairwise_cipher),
            .rsn_selection_ie =
                load32(node_bytes +
                       offsetof(struct net80211_node, rsn_selection_ie)),
            .owe_dhie = load32(
                node_bytes + offsetof(struct net80211_node, owe_dh_ie)),
            .subtype = subtype,
            .rsnxe_len = load16(
                node_bytes +
                offsetof(struct net80211_node, assoc_rsnxe_len)),
            .wpa_ie_len =
                node_bytes[offsetof(struct net80211_node, wpa_ie_len)],
            .owe_dh_len =
                node_bytes[offsetof(struct net80211_node, owe_dh_ie_len)],
        };

        uint8_t *callbacks =
            load_ptr(cnx_join_ic + offsetof(struct ieee80211com, wpa_cb));
        join_cb_t join_cb =
            (join_cb_t)(uintptr_t)load32(
                callbacks + offsetof(struct wpa_funcs, wpa_ap_join));
        if (join_cb(&scratch.request) == 0)
            return;

        node_bytes[offsetof(struct net80211_node, security_protocol)] = 1;
        callbacks =
            load_ptr(cnx_join_ic + offsetof(struct ieee80211com, wpa_cb));
        uint32_t node_context =
            load32(node_bytes + offsetof(struct net80211_node, wpa_sm));
        amsdu_cb_t amsdu_cb =
            (amsdu_cb_t)(uintptr_t)load32(
                callbacks +
                offsetof(struct wpa_funcs, wpa_ap_get_peer_spp_msg));
        join_deny_flag = 0;
        amsdu_cb(node_context, &amsdu_first, &amsdu_second);
        ieee80211_amsdu_negotiate(node, amsdu_first, amsdu_second);
    } else {
        wifi_log(1, 4, 4, "join success, ap send assoc response");
        join_deny_flag = 0;
        ieee80211_send_mgmt(node, subtype, 0);
    }

    flags = load32(node_bytes + offsetof(struct net80211_node, flags));
    if (flags & NET80211_NODE_F_SAE_AUTH_DONE)
        store32(node_bytes + offsetof(struct net80211_node, flags),
                flags & ~NET80211_NODE_F_SAE_AUTH_DONE);

    if (load32(cnx_join_ic +
               offsetof(struct ieee80211com, mesh_enabled)) != 0 &&
        node_bytes[offsetof(struct net80211_node, is_mesh)] == 0) {
        uint8_t *related =
            load_ptr(owner + offsetof(struct net80211_vap, nodes));
        related[offsetof(struct net80211_node, non_mesh_connections)] =
            (uint8_t)(related[offsetof(struct net80211_node,
                                      non_mesh_connections)] -
                      1);
    }
    return;

reject:
    ieee80211_send_mgmt(node, subtype, IEEE80211_STATUS_AP_UNABLE_TO_HANDLE);
    cnx_node_leave(node);
}
