/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/node.h"
#include "net80211/osi_funcs.h"

extern int cnx_node_is_existing(void *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int ieee80211_send_mgmt(void *, uint32_t, uint32_t);
extern void pwrsave_flushq(void *, uint32_t);
extern void cnx_node_leave(void *);
extern int hostap_query_mac_in_list(const uint8_t *, uint32_t);
extern void create_new_bss_for_sa_query_failed_sta(const uint8_t *);
extern int hostap_del_mac_info_from_list(const uint8_t *, uint32_t);

void ap_sa_query_timeout_process(struct net80211_node *ni)
{
    if (cnx_node_is_existing(ni) == 0) {
        wifi_log(1u, 0x10004u, 2u, "BSS already removed, simply leave...");
        return;
    }

    g_osi_funcs_p->_timer_disarm(ni->sa_query_retry_timer);
    g_osi_funcs_p->_timer_done(ni->sa_query_retry_timer);

    wifi_log(1u, 64u, 3u, "STA not responded to %d SA Query attempts, Reset connection sending disassoc",
             (unsigned)ni->sa_query_count);

    ni->sa_query_count = 0;
    ni->sa_query_pending = 0;

    int result = ieee80211_send_mgmt(ni, 160u, 2u);
    ni->leave_reason = 209u;
    pwrsave_flushq(ni, 0u);

    if (result != 0) {
        uint8_t mac[6];

        /* Keep the external memcpy call even when optimizing. */
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy(mac, ni->macaddr, sizeof mac);
        cnx_node_leave(ni);

        if (hostap_query_mac_in_list(mac, 1u) != 0) {
            create_new_bss_for_sa_query_failed_sta(mac);
            (void)hostap_del_mac_info_from_list(mac, 1u);
        }
    }
}
