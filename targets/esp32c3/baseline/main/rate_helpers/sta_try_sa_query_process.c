/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/action.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int ieee80211_send_action(void *, uint32_t, uint32_t, void *);
extern void sta_sa_query_timeout(void);
extern void sta_try_sa_query(void);
extern void sta_sa_query_process_timeout(void);

static void timer_stop(void *timer)
{
    g_osi_funcs_p->_timer_disarm(timer);
    g_osi_funcs_p->_timer_done(timer);
}

void sta_try_sa_query_process(void)
{
    struct net80211_node *bss = net80211_sta_vap()->bss;

    if (bss == NULL) {
        wifi_log(1, 0x10004, 2, "BSS already removed, simply leave...");
        return;
    }

    if (bss->sa_query_count == 0) {
        const uint8_t *mac = bss->macaddr;
        wifi_log(1, 64, 3, "starting SA query procedure with AP(%02x:%02x:%02x:%02x:%02x:%02x)",
                 (unsigned)mac[0], (unsigned)mac[1], (unsigned)mac[2],
                 (unsigned)mac[3], (unsigned)mac[4], (unsigned)mac[5]);
        bss->sa_query_pending = true;

        timer_stop(bss->sa_query_timeout_timer);
        g_osi_funcs_p->_timer_setfn(bss->sa_query_timeout_timer, (void *)sta_sa_query_timeout, NULL);
        g_osi_funcs_p->_timer_arm(bss->sa_query_timeout_timer,
                                  IEEE80211_SA_QUERY_TIMEOUT_MS, false);

        timer_stop(bss->sa_query_retry_timer);
        g_osi_funcs_p->_timer_setfn(bss->sa_query_retry_timer, (void *)sta_try_sa_query, NULL);
        g_osi_funcs_p->_timer_arm(bss->sa_query_retry_timer,
                                  IEEE80211_SA_QUERY_RETRY_MS, true);
    }

    uint32_t count = bss->sa_query_count;
    uint16_t id;

    if (count == 0) {
        g_osi_funcs_p->_get_random((uint8_t *)&bss->sa_query_trans_id,
                                   sizeof bss->sa_query_trans_id);
        id = (uint16_t)(bss->sa_query_trans_id %
                        IEEE80211_SA_QUERY_ID_MODULUS);
    } else if (count == IEEE80211_SA_QUERY_MAX_ATTEMPTS) {
        timer_stop(bss->sa_query_timeout_timer);
        sta_sa_query_process_timeout();
        return;
    } else {
        id = (uint16_t)(bss->sa_query_trans_id + 1u);
    }

    bss->sa_query_trans_id = id;
    ieee80211_send_action(bss, IEEE80211_ACTION_CAT_SA_QUERY,
                          IEEE80211_ACTION_SA_QUERY_REQUEST,
                          &bss->sa_query_trans_id);
    bss->sa_query_count = bss->sa_query_count + 1u;
}
