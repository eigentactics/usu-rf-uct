/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/node.h"
#include "net80211/osi_funcs.h"

extern int cnx_node_is_existing(void *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ap_sa_query_timeout(void *);
extern void ap_try_sa_query(void *);
extern void ap_sa_query_timeout_process(struct net80211_node *);
extern void ieee80211_send_action(void *, uint32_t, uint32_t, void *);

static void timer_stop(void *timer)
{
    g_osi_funcs_p->_timer_disarm(timer);
    g_osi_funcs_p->_timer_done(timer);
}

void ap_try_sa_query_process(struct net80211_node *ni)
{
    if (!cnx_node_is_existing(ni)) {
        wifi_log(1, 0x10004, 2, "BSS already removed, simply leave...");
        return;
    }

    if (ni->sa_query_count == 0) {
        const uint8_t *mac = ni->macaddr;
        wifi_log(1, 64, 3, "starting SA query procedure with STA(%02x:%02x:%02x:%02x:%02x:%02x)",
                 (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
                 (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5]);

        ni->sa_query_pending = 1;

        timer_stop(ni->sa_query_timeout_timer);
        g_osi_funcs_p->_timer_setfn(ni->sa_query_timeout_timer, (void *)ap_sa_query_timeout, ni);
        g_osi_funcs_p->_timer_arm(ni->sa_query_timeout_timer, 1024, 0);

        timer_stop(ni->sa_query_retry_timer);
        g_osi_funcs_p->_timer_setfn(ni->sa_query_retry_timer, (void *)ap_try_sa_query, ni);
        g_osi_funcs_p->_timer_arm(ni->sa_query_retry_timer, 200, 1);
    }

    uint32_t count = ni->sa_query_count;
    uint16_t transaction_id;

    if (count == 0) {
        g_osi_funcs_p->_get_random((uint8_t *)&ni->sa_query_trans_id, 2);
        transaction_id = (uint16_t)(ni->sa_query_trans_id % 65525u);
    } else if (count == 10) {
        timer_stop(ni->sa_query_timeout_timer);
        ap_sa_query_timeout_process(ni);
        return;
    } else {
        transaction_id = (uint16_t)(ni->sa_query_trans_id + 1u);
    }

    ni->sa_query_trans_id = transaction_id;
    ieee80211_send_action(ni, 8, 0, &ni->sa_query_trans_id);
    ni->sa_query_count = ni->sa_query_count + 1u;
}
