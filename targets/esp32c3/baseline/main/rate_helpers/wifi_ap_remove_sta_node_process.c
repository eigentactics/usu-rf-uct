/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern struct net80211_node *cnx_node_search(const uint8_t *);
extern void cnx_node_leave(void *);
extern int hostap_query_mac_in_list(const uint8_t *, int);
extern int hostap_add_in_mac_list(const uint8_t *, int);
extern void hostap_del_mac_info_from_list(const uint8_t *, int);
extern void wifi_log(int, int, int, const char *, ...);

/* The RV32 caller tests a0 after this call despite the void declaration. */
extern int send_mgmt_result(void *, uint32_t, uint32_t)
    __asm__("ieee80211_send_mgmt");

#define IEEE80211_FC0_SUBTYPE_DEAUTH 0xc0

static void log_mac(const char *format, const uint8_t *mac)
{
    wifi_log(1, 4, 4, format,
             (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
             (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5]);
}

/*
 * Request (esp_wifi_ap_deauth_internal): arg.bytes[2] the reason code,
 * arg2 the station address. The broadcast address deauthenticates every
 * station with one frame.
 */
int wifi_ap_remove_sta_node_process(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    if (req == NULL)
        return ESP_ERR_INVALID_ARG;

    const uint8_t *mac = req->arg2.cptr;
    if (mac == NULL)
        return ESP_ERR_INVALID_ARG;

    struct net80211_vap *ap = net80211_ap_vap();
    uint16_t reason = req->arg.bytes[2];
    struct net80211_node *node = cnx_node_search(mac);

    if (node == NULL) {
        log_mac("station %02x:%02x:%02x:%02x:%02x:%02x not found", mac);
        return ESP_ERR_NOT_FOUND;
    }

    if (node == ap->nodes[0]) {
        wifi_log(1, 4, 4, "Removing nodes for all stations ");
        int sent = send_mgmt_result(node, IEEE80211_FC0_SUBTYPE_DEAUTH, reason);

        for (unsigned i = 1; i <= g_wifi_nvs->ap_max_conn; ++i) {
            struct net80211_node *station = *net80211_ap_node_slot(ap, i);
            if (station != NULL) {
                station->leave_reason = reason;
                if (sent != 0)
                    cnx_node_leave(station);
            }
        }
        return 0;
    }

    log_mac("Removing node for station %02x:%02x:%02x:%02x:%02x:%02x", mac);
    if (hostap_query_mac_in_list(mac, 0) != 0) {
        log_mac("deauth already sent to station %02x:%02x:%02x:%02x:%02x:%02x", mac);
        node->leave_reason = reason;
        cnx_node_leave(node);
        return 0;
    }

    int added = hostap_add_in_mac_list(mac, 0);
    int sent = send_mgmt_result(node, IEEE80211_FC0_SUBTYPE_DEAUTH, reason);
    node->leave_reason = reason;

    if (sent != 0) {
        if (added == 0)
            hostap_del_mac_info_from_list(mac, 0);
        cnx_node_leave(node);
    }

    return 0;
}
