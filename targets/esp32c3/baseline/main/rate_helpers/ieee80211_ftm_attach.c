/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ieee80211_register_ftm_timer(void);
extern void ieee80211_send_action_register(uint32_t, uint32_t, void *);
extern void ieee80211_recv_action_register(uint32_t, uint32_t, void *);
extern void ic_register_tx_cb(void *, uint32_t, uint32_t);
extern void ic_register_ftm_callbacks(void *, void *, void *);

extern void public_send_action_ftm_req(void);
extern void public_send_action_ftm_resp(void);
extern void public_recv_action_ftm_req(void);
extern void public_recv_action_ftm_resp(void);
extern void ieee80211_ftm_request_txcb(void *);
extern void ieee80211_ftm_measurement_txcb(void *);
extern void ftm_record_t1t4_cb(void);
extern void ftm_record_t2t3_cb(void);
extern void ftm_set_t1t4_cb(void);

__attribute__((weak)) int ieee80211_ftm_attach(void)
{
    ieee80211_register_ftm_timer();

    ieee80211_send_action_register(4, 32, (void *)public_send_action_ftm_req);
    ieee80211_send_action_register(4, 33, (void *)public_send_action_ftm_resp);
    ieee80211_recv_action_register(4, 32, (void *)public_recv_action_ftm_req);
    ieee80211_recv_action_register(4, 33, (void *)public_recv_action_ftm_resp);

    ic_register_tx_cb((void *)ieee80211_ftm_request_txcb, 15, 1);
    ic_register_tx_cb((void *)ieee80211_ftm_measurement_txcb, 14, 1);
    ic_register_ftm_callbacks((void *)ftm_record_t1t4_cb,
                              (void *)ftm_record_t2t3_cb,
                              (void *)ftm_set_t1t4_cb);

    return 0;
}
