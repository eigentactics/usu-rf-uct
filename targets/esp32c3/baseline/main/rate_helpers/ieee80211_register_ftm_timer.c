/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/timer.h"

extern int ieee80211_send_ftmr(struct net80211_timer_msg *);
extern int ieee80211_tx_ftm_msmt(struct net80211_timer_msg *);
extern int ieee80211_ftm_req_timeout(struct net80211_timer_msg *);
extern int ieee80211_ftm_sess_timeout(struct net80211_timer_msg *);

void ieee80211_register_ftm_timer(void)
{
    for (unsigned i = 0; i < NET80211_TIMER_INFO_COUNT; ++i) {
        net80211_timer_handler_t handler;

        switch (g_timer_info[i].id) {
        case NET80211_TIMER_SEND_FTMR:
            handler = ieee80211_send_ftmr;
            break;
        case NET80211_TIMER_TX_FTM_MSMT:
            handler = ieee80211_tx_ftm_msmt;
            break;
        case NET80211_TIMER_FTM_REQ_TIMEOUT:
            handler = ieee80211_ftm_req_timeout;
            break;
        case NET80211_TIMER_FTM_SESS_TIMEOUT:
            handler = ieee80211_ftm_sess_timeout;
            break;
        default:
            continue;
        }

        *(volatile net80211_timer_handler_t *)&g_timer_info[i].handler = handler;
    }
}
