/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/action.h"

extern int ieee80211_recv_action_register(int, int, void *);
extern int ieee80211_send_action_register(int, int, void *);

extern int ieee80211_recv_sa_query_req(uint8_t *, const uint8_t *,
                                       const uint8_t *, const uint8_t *);
extern int ieee80211_recv_sa_query_resp(uint8_t *, const uint8_t *,
                                        const uint8_t *, const uint8_t *);
extern int ieee80211_send_sa_query_req(uint8_t *, int, int, void *);
extern int ieee80211_send_sa_query_resp(uint8_t *, int, int, void *);

void ieee80211_setup_pmf(void)
{
    /* The ESP32-C3 ABI passes callback addresses in the void * argument. */
    (void)ieee80211_recv_action_register(
        IEEE80211_ACTION_CAT_SA_QUERY, IEEE80211_ACTION_SA_QUERY_REQUEST,
        (void *)ieee80211_recv_sa_query_req);
    (void)ieee80211_recv_action_register(
        IEEE80211_ACTION_CAT_SA_QUERY, IEEE80211_ACTION_SA_QUERY_RESPONSE,
        (void *)ieee80211_recv_sa_query_resp);
    (void)ieee80211_send_action_register(
        IEEE80211_ACTION_CAT_SA_QUERY, IEEE80211_ACTION_SA_QUERY_REQUEST,
        (void *)ieee80211_send_sa_query_req);
    (void)ieee80211_send_action_register(
        IEEE80211_ACTION_CAT_SA_QUERY, IEEE80211_ACTION_SA_QUERY_RESPONSE,
        (void *)ieee80211_send_sa_query_resp);
}
