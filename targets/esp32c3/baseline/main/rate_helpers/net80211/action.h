/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Ordinary IEEE 802.11 action categories dispatched by libnet80211. */
#ifndef NET80211_ACTION_H
#define NET80211_ACTION_H

#include <stddef.h>
#include <stdint.h>

struct net80211_sa_query_body {
    uint8_t category;
    uint8_t action;
    uint8_t transaction_id[2];
};

enum net80211_action_category {
    IEEE80211_ACTION_CAT_BLOCK_ACK = 3,
    IEEE80211_ACTION_CAT_PUBLIC = 4,
    IEEE80211_ACTION_CAT_HT = 7,
    IEEE80211_ACTION_CAT_SA_QUERY = 8,
    IEEE80211_ACTION_CAT_VENDOR = 127,
};

/* Categories 4..22 whose Action frames are not robust management frames. */
#define IEEE80211_ACTION_STANDARD_MAX       22
#define IEEE80211_ACTION_NONROBUST_MASK UINT32_C(0x00708890)

enum net80211_sa_query_action {
    IEEE80211_ACTION_SA_QUERY_REQUEST = 0,
    IEEE80211_ACTION_SA_QUERY_RESPONSE = 1,
};

enum net80211_block_ack_action {
    IEEE80211_ACTION_BA_ADDBA_REQUEST = 0,
    IEEE80211_ACTION_BA_ADDBA_RESPONSE = 1,
    IEEE80211_ACTION_BA_DELBA = 2,
};

#define IEEE80211_ACTION_BLOCK_ACK_COUNT 3u
#define IEEE80211_ACTION_PUBLIC_COUNT    34u
#define IEEE80211_ACTION_HT_COUNT        1u
#define IEEE80211_ACTION_SA_QUERY_COUNT  2u
#define IEEE80211_ACTION_VENDOR_COUNT    1u

#define IEEE80211_SA_QUERY_RETRY_MS        200u
#define IEEE80211_SA_QUERY_TIMEOUT_MS     1024u
#define IEEE80211_SA_QUERY_MAX_ATTEMPTS     10u
#define IEEE80211_SA_QUERY_ID_MODULUS \
    (UINT16_MAX - IEEE80211_SA_QUERY_MAX_ATTEMPTS)

_Static_assert(offsetof(struct net80211_sa_query_body, transaction_id) == 2,
               "SA Query transaction ID");
_Static_assert(sizeof(struct net80211_sa_query_body) == 4,
               "SA Query action body size");

#endif
