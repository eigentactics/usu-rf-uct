/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t s_tx_cacheq[2];
extern void *s_encap_amsdu_func;
extern void ieee80211_output_process(void);
extern void ieee80211_encap_amsdu(void);
extern void ic_register_net80211_tx_cb(void *);

int ieee80211_output_init(void)
{
    s_tx_cacheq[0] = 0;
    s_tx_cacheq[1] = (uint32_t)(uintptr_t)&s_tx_cacheq[0];

    ic_register_net80211_tx_cb((void *)ieee80211_output_process);
    s_encap_amsdu_func = (void *)ieee80211_encap_amsdu;

    return 0;
}
