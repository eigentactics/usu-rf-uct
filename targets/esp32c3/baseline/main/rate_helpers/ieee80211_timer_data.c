/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/timer.h"

extern int ieee80211_timer_connect(struct net80211_timer_msg *);
extern int ieee80211_scan_inter_chan(struct net80211_timer_msg *);
extern int ieee80211_scan_enter_op_chan(struct net80211_timer_msg *);
extern int ieee80211_csa(struct net80211_timer_msg *);
extern int ieee80211_probe_send(struct net80211_timer_msg *);
extern int ieee80211_beacon(struct net80211_timer_msg *);
extern int ieee80211_handshake(struct net80211_timer_msg *);
extern int ieee80211_chm_dwell(struct net80211_timer_msg *);
extern int ieee80211_addba(struct net80211_timer_msg *);
extern int ieee80211_auth(struct net80211_timer_msg *);
extern int ieee80211_assoc(struct net80211_timer_msg *);
extern int ieee80211_sta_try_sa_query(struct net80211_timer_msg *);
extern int ieee80211_sta_sa_query_timeout(struct net80211_timer_msg *);
extern int ieee80211_ap_sa_query_timeout(struct net80211_timer_msg *);
extern int ieee80211_ap_try_sa_query(struct net80211_timer_msg *);
extern int ieee80211_sta_retry_assoc(struct net80211_timer_msg *);
extern int ieee80211_ampdu_age_handle(struct net80211_timer_msg *);
extern int ieee80211_cnx_connect_next_ap(struct net80211_timer_msg *);
extern int ieee80211_send_wake_null(struct net80211_timer_msg *);
extern int ieee80211_sta_reset_rmac(struct net80211_timer_msg *);

struct net80211_timer_info g_timer_info[NET80211_TIMER_INFO_COUNT] = {
    { .id = NET80211_TIMER_CONNECT, .handler = ieee80211_timer_connect },
    { .id = NET80211_TIMER_SCAN_INTER_CHAN, .handler = ieee80211_scan_inter_chan },
    { .id = NET80211_TIMER_SCAN_ENTER_OP_CHAN, .handler = ieee80211_scan_enter_op_chan },
    { .id = NET80211_TIMER_CSA, .handler = ieee80211_csa },
    { .id = NET80211_TIMER_PROBE_SEND, .handler = ieee80211_probe_send },
    { .id = NET80211_TIMER_BEACON, .handler = ieee80211_beacon },
    { .id = NET80211_TIMER_HANDSHAKE, .handler = ieee80211_handshake },
    { .id = NET80211_TIMER_CHM_DWELL, .handler = ieee80211_chm_dwell },
    { .id = NET80211_TIMER_SEND_BEACON },
    { .id = NET80211_TIMER_ADDBA, .handler = ieee80211_addba },
    { .id = NET80211_TIMER_AUTH, .handler = ieee80211_auth },
    { .id = NET80211_TIMER_HOSTAP_HANDLE },
    { .id = NET80211_TIMER_ASSOC, .handler = ieee80211_assoc },
    { .id = NET80211_TIMER_STA_TRY_SA_QUERY, .handler = ieee80211_sta_try_sa_query },
    { .id = NET80211_TIMER_STA_SA_QUERY_TIMEOUT, .handler = ieee80211_sta_sa_query_timeout },
    { .id = NET80211_TIMER_AP_SA_QUERY_TIMEOUT, .handler = ieee80211_ap_sa_query_timeout },
    { .id = NET80211_TIMER_AP_TRY_SA_QUERY, .handler = ieee80211_ap_try_sa_query },
    { .id = NET80211_TIMER_STA_RETRY_ASSOC, .handler = ieee80211_sta_retry_assoc },
    { .id = 0x11 },
    { .id = NET80211_TIMER_AMPDU_AGE, .handler = ieee80211_ampdu_age_handle },
    { .id = NET80211_TIMER_SEND_FTMR },
    { .id = NET80211_TIMER_TX_FTM_MSMT },
    { .id = NET80211_TIMER_FTM_REQ_TIMEOUT },
    { .id = NET80211_TIMER_FTM_SESS_TIMEOUT },
    { .id = NET80211_TIMER_CNX_CONNECT_NEXT_AP, .handler = ieee80211_cnx_connect_next_ap },
    { .id = NET80211_TIMER_SEND_WAKE_NULL, .handler = ieee80211_send_wake_null },
    { .id = NET80211_TIMER_STA_RESET_RMAC, .handler = ieee80211_sta_reset_rmac },
    { .id = 0 },                         /* unused: never matched, entry 0 has ID 0 */
};
