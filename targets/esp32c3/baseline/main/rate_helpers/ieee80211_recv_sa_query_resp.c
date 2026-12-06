/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/action.h"
#include "net80211/hostap.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int hostap_query_mac_in_list(const uint8_t *, int);
extern void hostap_del_mac_info_from_list(const uint8_t *, int);

int ieee80211_recv_sa_query_resp(struct net80211_node *ni, const uint8_t *arg1,
                                 const uint8_t *resp, const uint8_t *arg3)
{
    (void)arg1;
    (void)arg3;

    if (ni->pmf_enabled == 0)
        return -1;
    if ((ni->flags & NET80211_NODE_F_CONNECTED) == 0)
        return -1;
    if (ni->sa_query_pending == 0)
        return 0;

    const size_t id_offset =
        offsetof(struct net80211_sa_query_body, transaction_id);
    const uint32_t id = (uint32_t)resp[id_offset] |
                        ((uint32_t)resp[id_offset + 1] << 8);
    const uint32_t last_id = ni->sa_query_trans_id;
    const uint32_t delta = ni->sa_query_count + id - last_id;

    /* The RV32 branch tests the wrapped result as a signed word. */
    if (delta == 0 || delta > INT32_MAX || id > last_id)
        return 0;

    wifi_log(1, 64, 3, "Rxd SA Query resp with matching transaction id %x",
             (unsigned)id);

    g_osi_funcs_p->_timer_disarm(ni->sa_query_retry_timer);
    g_osi_funcs_p->_timer_done(ni->sa_query_retry_timer);
    g_osi_funcs_p->_timer_disarm(ni->sa_query_timeout_timer);
    g_osi_funcs_p->_timer_done(ni->sa_query_timeout_timer);

    const uint8_t *mac = ni->macaddr;
    wifi_log(1, 64, 2,
             "This was attack!!! <%02x:%02x:%02x:%02x:%02x:%02x> "
             "responded within %d SA Query attempts.",
             (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
             (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5],
             (int)ni->sa_query_count);

    ni->sa_query_pending = 0;
    ni->sa_query_count = 0;

    if (hostap_query_mac_in_list(mac, HOSTAP_MAC_LIST_SA_QUERY) != 0)
        hostap_del_mac_info_from_list(mac, HOSTAP_MAC_LIST_SA_QUERY);

    return 0;
}
