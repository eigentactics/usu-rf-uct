/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/node.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

/* g_ic as bytes; this partial-evidence body keeps its original accesses. */
extern uint8_t g_ic_bytes[] __asm__("g_ic");

extern void wifi_log(int, int, int, const char *, ...);
extern void *cnx_node_search(const uint8_t *);
extern int hostap_query_mac_in_list(const uint8_t *, int);
extern int hostap_add_in_mac_list(const uint8_t *, int);
extern void hostap_del_mac_info_from_list(const uint8_t *, int);
extern int ieee80211_send_mgmt(void *, uint32_t, uint32_t);
extern int ieee80211_is_robust_mgmt_frm(uint8_t, uint8_t);
extern void *ieee80211_get_robustmgtframe(uint8_t **, uint32_t, uint32_t,
                                        void *);
extern void *ieee80211_getmgtframe(uint8_t **, uint32_t, uint32_t);
extern void ieee80211_set_tx_desc(void *, void *, uint32_t, uint32_t, uint32_t);
extern int ieee80211_mgmt_output(void *, void *, uint8_t);

static uint32_t load_u32(const void *address)
{
    uint32_t value;
    memcpy(&value, address, sizeof value);
    return value;
}

static uint8_t *load_ptr(const void *address)
{
    uint8_t *value;
    memcpy(&value, address, sizeof value);
    return value;
}

static void store_u16(void *address, uint16_t value)
{
    memcpy(address, &value, sizeof value);
}

/* Management subtype bytes (frame control byte 0). */
#define MGMT_ASSOC_RESP     0x10u
#define MGMT_REASSOC_RESP   0x30u
#define MGMT_AUTH           0xb0u
#define MGMT_DEAUTH         0xc0u
#define MGMT_ACTION         0xd0u

/* hostap MAC lists that suppress duplicate frames per station. */
#define MAC_LIST_DEAUTH         0
#define MAC_LIST_AUTH           2
#define MAC_LIST_ASSOC_RESP     3

static int management_mac_list(uint8_t subtype)
{
    if (subtype == MGMT_AUTH)
        return MAC_LIST_AUTH;
    if (subtype == MGMT_DEAUTH)
        return MAC_LIST_DEAUTH;
    return -1;
}

static void log_duplicate(const char *format, const uint8_t *mac)
{
    wifi_log(1, 4, 4, format,
             (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
             (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5]);
}

/* Offsets into the request: its struct wifi_mgmt_frm_req starts at +20. */
#define REQ(f)  (req + WIFI_IOCTL_MGMT_FRM_REQ_OFFSET + offsetof(struct wifi_mgmt_frm_req, f))
#define NODE(f) (node + offsetof(struct net80211_node, f))

int wifi_send_mgmt_frame(void *arg)
{
    uint8_t *req = arg;
    const uint8_t *mac = REQ(da);
    uint32_t iface = load_u32(REQ(ifx));
    uint8_t *vap = load_ptr(g_ic_bytes + (iface == WIFI_IF_STA ? offsetof(struct ieee80211com, sta_vif)
                                                            : offsetof(struct ieee80211com, ap_vif)));
    uint8_t *node;
    uint8_t *frame;
    uint8_t *payload;
    bool robust = false;
    bool added = false;
    uint32_t length;
    int result;

    if (vap == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_ioctl.c", 5959);
        for (;;) {
        }
    }

    if (iface == WIFI_IF_AP)
        node = cnx_node_search(mac);
    else
        node = load_ptr(vap + offsetof(struct net80211_vap, bss));

    iface = load_u32(REQ(ifx));
    if (node == NULL) {
        wifi_log(1, 2, 1, "failed to find bss node (ifx=%d)", (int)iface);
        return ESP_ERR_NOT_FOUND;
    }

    if (iface == WIFI_IF_AP) {
        int list = management_mac_list(*REQ(subtype));

        if (list >= 0) {
            if (hostap_query_mac_in_list(mac, list) != 0) {
                log_duplicate(
                    list == MAC_LIST_AUTH
                    ? "auth frame already sent to %02x:%02x:%02x:%02x:%02x:%02x"
                    : "deauth frame already sent to %02x:%02x:%02x:%02x:%02x:%02x",
                    mac);
                return 0;
            }
            iface = load_u32(REQ(ifx));
        }

        if (iface == WIFI_IF_AP && (*REQ(subtype) & ~(MGMT_ASSOC_RESP ^ MGMT_REASSOC_RESP) & 0xffu) == MGMT_ASSOC_RESP) {
            if (*REQ(data) != 0) {
                if (hostap_query_mac_in_list(mac, MAC_LIST_ASSOC_RESP) != 0) {
                    log_duplicate(
                        "assoc resp already sent to %02x:%02x:%02x:%02x:%02x:%02x",
                        mac);
                    return 0;
                }
            }

            if (*REQ(data) == 0)
                wifi_log(1, 4, 4, "join success bss=%p, ap send assoc response",
                         (void *)node);

            if (*REQ(data) != 0)
                added = hostap_add_in_mac_list(mac, MAC_LIST_ASSOC_RESP) == 0;

            result = ieee80211_send_mgmt(node, *REQ(subtype), *REQ(data));
            if (result != 0 && added)
                hostap_del_mac_info_from_list(mac, MAC_LIST_ASSOC_RESP);
            return result;
        }
    }

    if (*NODE(pmf_enabled) != 0 && (load_u32(NODE(flags)) & NET80211_NODE_F_CONNECTED) != 0) {
        uint8_t subtype = *REQ(subtype);
        uint8_t category = subtype == MGMT_ACTION ? *REQ(data) : 0;
        robust = ieee80211_is_robust_mgmt_frm(subtype, category) != 0;
    }

    length = load_u32(REQ(data_len));
    if (robust)
        frame = ieee80211_get_robustmgtframe(&payload, 24, length, node);
    else
        frame = ieee80211_getmgtframe(&payload, 24, length);

    if (frame == NULL) {
        wifi_log(1, 64, 2, "packet allocation failed\n");
        return ESP_ERR_NO_MEM;
    }

    if (robust) {
        uint8_t *flags = load_ptr(frame + offsetof(struct net80211_ebuf, txdesc)); /* txdesc->flags */
        uint32_t value = load_u32(flags) | 1u;
        memcpy(flags, &value, sizeof value);
    }

    length = load_u32(REQ(data_len));
    store_u16(frame + offsetof(struct net80211_ebuf, hdr_len), 24);
    if (length != 0)
        memcpy(payload, REQ(data), length);
    store_u16(frame + offsetof(struct net80211_ebuf, len), (uint16_t)load_u32(REQ(data_len)));

    ieee80211_set_tx_desc(node, frame, 7, 0, 0);

    if (load_u32(REQ(ifx)) == WIFI_IF_AP) {
        int list = management_mac_list(*REQ(subtype));
        if (list >= 0)
            added = hostap_add_in_mac_list(mac, list) == 0;
    }

    result = ieee80211_mgmt_output(node, frame, *REQ(subtype));
    if (result != 0 && added && load_u32(REQ(ifx)) == WIFI_IF_AP) {
        int list = management_mac_list(*REQ(subtype));
        if (list >= 0)
            hostap_del_mac_info_from_list(mac, list);
    }
    return result;
}

#undef NODE
#undef REQ
