/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/node.h"
#include "net80211/wifi_defs.h"

extern struct net80211_node *cnx_node_search(const uint8_t *);
/* Retail callers leave a second, ignored argument in a1. */
extern void ieee80211_psq_init(struct net80211_psq *, int);
extern void wifi_event_post(int, const void *, uint32_t);
extern void wifi_log(int, int, int, const char *, ...);

/* Request (esp_wifi_ap_notify_node_sae_auth_done): arg2 the station address. */
int wifi_ap_sta_sae_auth_done_process(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    const uint8_t *mac;
    struct net80211_node *node;
    uint32_t flags;

    if (req == NULL)
        return ESP_ERR_INVALID_ARG;

    mac = req->arg2.cptr;
    if (mac == NULL)
        return ESP_ERR_INVALID_ARG;

    node = cnx_node_search(mac);
    if (node == NULL) {
        wifi_log(1, 4, 4, "station %02x:%02x:%02x:%02x:%02x:%02x not found",
                 (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
                 (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5]);
        return ESP_ERR_NOT_FOUND;
    }

    flags = node->flags;
    if ((flags & NET80211_NODE_F_SAE_AUTH_STARTED) == 0) {
        node->flags = flags | NET80211_NODE_F_SAE_AUTH_STARTED;
        ieee80211_psq_init(&node->psq_state, 0);
    } else {
        if ((flags & NET80211_NODE_F_CONNECTED) != 0) {
            _Alignas(4) uint8_t event[
                sizeof(struct wifi_event_ap_stadisconnected)];

            memcpy(event + offsetof(struct wifi_event_ap_stadisconnected, mac),
                   node->macaddr,
                   sizeof(((struct wifi_event_ap_stadisconnected *)0)->mac));
            event[offsetof(struct wifi_event_ap_stadisconnected, aid)] =
                (uint8_t)node->associd;
            /* The original leaves byte 7 (is_mesh_child) unwritten. */
            event[offsetof(struct wifi_event_ap_stadisconnected, reason)] = 2;
            event[offsetof(struct wifi_event_ap_stadisconnected, reason) + 1] = 0;
            wifi_event_post(NET80211_WIFI_EVENT_AP_STADISCONNECTED, event,
                            sizeof event);
        }
        node->flags |= NET80211_NODE_F_SAE_AUTH_DONE;
    }

    wifi_log(1, 4, 4, "Setting flags:%d for station %02x:%02x:%02x:%02x:%02x:%02x",
             (unsigned)node->flags,
             (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
             (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5]);
    return 0;
}
