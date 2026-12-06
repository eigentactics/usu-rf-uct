/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "core/misc_nvs.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"

/* Unsized views preserve the retail-like -Os instruction schedule. */
extern uint8_t sta_rx_eapol_ic_bytes[] __asm__("g_ic");
extern uint8_t *sta_rx_eapol_misc_bytes __asm__("g_misc_nvs");
extern void **sta_rx_eapol_osi_slots __asm__("g_osi_funcs_p");
extern uint8_t send_wake_null_timer[20];
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

#define IC_ADDR(member) \
    (sta_rx_eapol_ic_bytes + NET80211_IC_OFFSET(member))
#define MISC_ADDR(member) \
    (sta_rx_eapol_misc_bytes + offsetof(struct misc_nvs, member))
#define NODE_ADDR(node, member) \
    ((node) + offsetof(struct net80211_node, member))
#define OSI_SLOT(member) \
    sta_rx_eapol_osi_slots[offsetof(struct wifi_osi_funcs, member) / \
                           sizeof(void *)]
#define VAP_ADDR(vap, member) \
    ((vap) + offsetof(struct net80211_vap, member))

typedef int (*rx_cb)(uint8_t *, uint8_t *, int);
typedef int (*rx_with_addr_cb)(uint8_t *, uint8_t *, int, uint8_t *);
typedef void (*rx_result_cb)(int);
typedef void (*addr_cb)(uint8_t *);
typedef void (*timer_cb)(void *);
typedef void (*coex_release_cb)(uint32_t);

static inline uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static inline uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static inline uintptr_t load_addr(const uint8_t *p)
{
    return (uintptr_t)load_le32(p);
}

static inline uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)load_addr(p);
}

static inline uint8_t *frame_data(const uint8_t *rx)
{
    return load_ptr(load_ptr(rx + offsetof(struct net80211_ebuf, desc)) +
                    offsetof(struct net80211_lldesc, buf));
}

static inline int node_flag(const uint8_t *sta)
{
    return (int)(load_le32(
        NODE_ADDR(load_ptr(VAP_ADDR(sta, bss)), flags)) &
        NET80211_NODE_F_CONNECTED);
}

static inline int uses_addr_callback(uint8_t mode)
{
    return mode == NET80211_AUTH_WPA2_ENT ||
           mode == NET80211_AUTH_WPA2_ENT_SHA256 ||
           mode == NET80211_AUTH_WPA2_ENT_SHA384_SUITE_B;
}

int sta_rx_eapol(uint8_t *sta, uint8_t *header, uint8_t *rx)
{
    uint8_t *frame = frame_data(rx);
    uint8_t *ops;
    uintptr_t entry;
    uint16_t ethertype;
    int result;

    if (load_le32(MISC_ADDR(wps_type)) != 0 &&
        load_le32(MISC_ADDR(wps_status)) == 2) {
        ops = load_ptr(IC_ADDR(wps_cb));
        if (ops != 0 && (entry = load_addr(ops + 8)) != 0) {
            result = ((rx_cb)entry)(
                frame + offsetof(struct net80211_ether_header, src),
                frame + sizeof(struct net80211_ether_header),
                (int)load_le16(rx + offsetof(struct net80211_ebuf, len)) -
                    (int)sizeof(struct net80211_ether_header));
            wifi_log(1, 36, 4, result == 0 ?
                     "wps handle eapol succeed" :
                     "wps handle eapol fail");
        }
        return 1;
    }

    ethertype = load_le16(
        frame + offsetof(struct net80211_ether_header, type));
    if (ethertype != NET80211_ETHERTYPE_EAPOL_LE &&
        ethertype != NET80211_ETHERTYPE_WAPI_LE)
        return 1 + node_flag(sta);

    ((timer_cb)OSI_SLOT(_timer_disarm))(send_wake_null_timer);
    ((timer_cb)OSI_SLOT(_timer_done))(send_wake_null_timer);

    if (!node_flag(sta) &&
        (uint8_t)(header[offsetof(struct net80211_node, security_protocol)] -
                  NET80211_SECURITY_PROTOCOL_WPA) >
            NET80211_SECURITY_PROTOCOL_WAPI - NET80211_SECURITY_PROTOCOL_WPA)
        return 1;

    if (uses_addr_callback(*IC_ADDR(sta_security.authmode))) {
        uint8_t *addr = header + offsetof(struct net80211_node, macaddr);

        ops = load_ptr(IC_ADDR(wpa2_cb));
        if (ops == 0 || (entry = load_addr(ops)) == 0)
            return 1;

        result = ((rx_with_addr_cb)entry)(
            frame + offsetof(struct net80211_ether_header, src),
            frame_data(rx) + sizeof(struct net80211_ether_header),
            (int)load_le16(rx + offsetof(struct net80211_ebuf, len)) -
                (int)sizeof(struct net80211_ether_header), addr);

        switch (load_le32(IC_ADDR(wpa2_ent_state))) {
        case 2:
            ops = load_ptr(IC_ADDR(wpa_cb));
            if (ops != 0 &&
                (entry = load_addr(ops +
                                   offsetof(struct wpa_funcs,
                                            wpa_config_bss))) != 0)
                ((addr_cb)entry)(addr);
            break;
        case 3:
            ops = load_ptr(IC_ADDR(wpa2_cb));
            if (ops != 0 &&
                (entry = load_addr(ops +
                                   offsetof(struct wpa2_funcs,
                                            wpa2_deinit))) != 0)
                ((rx_result_cb)entry)(result);
            break;
        }
        return 1;
    }

    if (header[offsetof(struct net80211_node, security_protocol)] ==
        NET80211_SECURITY_PROTOCOL_WAPI) {
        if (load_le16(frame + offsetof(struct net80211_ether_header, type)) ==
            NET80211_ETHERTYPE_WAPI_LE) {
            ops = load_ptr(IC_ADDR(wapi_cb));
            if (ops != 0 && (entry = load_addr(ops)) != 0)
                ((rx_cb)entry)(
                    frame + offsetof(struct net80211_ether_header, src),
                    frame_data(rx) + sizeof(struct net80211_ether_header),
                    (int)load_le16(rx + offsetof(struct net80211_ebuf, len)) -
                        (int)sizeof(struct net80211_ether_header));
        }
        return 1;
    }

    wifi_log(1, 36, 5, "wpa_psk start");
    if (uses_addr_callback(*IC_ADDR(sta_security.authmode)) &&
        load_le32(IC_ADDR(wpa2_ent_state)) != WPA2_ENT_EAP_STATE_SUCCESS)
        return 1;

    ((coex_release_cb)OSI_SLOT(_coex_wifi_release))(40);

    ops = load_ptr(IC_ADDR(wpa_cb));
    if (ops != 0) {
        entry = load_addr(ops +
                          offsetof(struct wpa_funcs, wpa_sta_rx_eapol));
        result = ((rx_cb)entry)(
            frame + offsetof(struct net80211_ether_header, src),
            frame_data(rx) + sizeof(struct net80211_ether_header),
            (int)load_le16(rx + offsetof(struct net80211_ebuf, len)) -
                (int)sizeof(struct net80211_ether_header));
        wifi_log(1, 36, 5, result == 0 ?
                 "wpa_psk handle fail" :
                 "wpa_psk handle succeed");
    }

    return 1;
}

#undef VAP_ADDR
#undef OSI_SLOT
#undef NODE_ADDR
#undef MISC_ADDR
#undef IC_ADDR
