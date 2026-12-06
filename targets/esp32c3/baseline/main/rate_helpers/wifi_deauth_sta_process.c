/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern void ieee80211_send_mgmt(void *, uint32_t, uint32_t);
extern void cnx_node_leave(void *);

/* The original caller tests the raw RV32 a0 value after each call,
   even though the available declaration has a void return type. */
extern uint32_t send_mgmt_a0(void *, uint32_t, uint32_t)
    __asm__("ieee80211_send_mgmt");

static void deauth_node(struct net80211_vap *ap, unsigned int aid)
{
    struct net80211_node *node = *net80211_ap_node_slot(ap, aid);

    if (node == NULL)
        return;

    /* IEEE80211_FC0_SUBTYPE_DISASSOC and _DEAUTH, reason 2 (previous authentication no longer valid) */
    uint32_t disassoc_result = send_mgmt_a0(node, 0xa0u, 2u);
    uint32_t deauth_result = send_mgmt_a0(node, 0xc0u, 2u);

    node->leave_reason = 2u;

    if (deauth_result != 0u && disassoc_result != 0u)
        cnx_node_leave(node);
}

/* arg2 holds the AID to deauthenticate; 0 deauthenticates every station. */
int wifi_deauth_sta_process(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    struct net80211_vap *ap = net80211_ap_vap();
    if (ap == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_nvs *nvs = g_wifi_nvs;
    uint8_t mode = nvs->opmode;
    if (mode != WIFI_MODE_AP && mode != WIFI_MODE_APSTA)
        return ESP_ERR_WIFI_MODE;

    if ((ap->started & NET80211_VAP_AP_STARTED) == 0u)
        return ESP_ERR_WIFI_NOT_STARTED;

    uint16_t aid = (uint16_t)req->arg2.u32;

    if (aid > nvs->ap_max_conn)
        return ESP_ERR_INVALID_ARG;

    if (aid != 0u) {
        deauth_node(ap, aid);
    } else {
        for (uint8_t i = 1u; i <= g_wifi_nvs->ap_max_conn; ++i)
            deauth_node(ap, i);
    }

    return 0;
}
