/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern uint8_t s_rmac_was_enabled;
extern void ieee80211_ifdetach(void);
extern void ic_deinit(void);
extern void wifi_nvs_deinit(void);

int wifi_deinit(void)
{
    ieee80211_ifdetach();
    ic_deinit();
    wifi_nvs_deinit();
    if (s_rmac_was_enabled != 0) {
        void *timer = g_ic.rmac_timer;
        g_osi_funcs_p->_timer_disarm(timer);
        g_osi_funcs_p->_timer_done(timer);
        g_ic.rmac_reset_pending = 0;
    }
    g_ic.init_state = 0;
    return 0;
}
