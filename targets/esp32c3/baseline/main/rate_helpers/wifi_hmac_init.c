/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int ieee80211_ifattach(void);
extern void ieee80211_output_init(void);
extern void ieee80211_pm_tx_null_process(void);
extern void ieee80211_timer_do_process(void);
extern void ic_register_pm_tx_null_cb(void *);
extern void ic_register_timer_cb(void *);
extern void ieee80211_cnx_attach(void);

int wifi_hmac_init(void)
{
    int status = ieee80211_ifattach();

    if (status != 0)
        return status;

    ieee80211_output_init();
    ic_register_pm_tx_null_cb((void *)ieee80211_pm_tx_null_process);
    ic_register_timer_cb((void *)ieee80211_timer_do_process);
    ieee80211_cnx_attach();

    return status;
}
