/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/osi_funcs.h"
#include "net80211/timer.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int wifi_api_lock(void);
extern int wifi_get_init_state(void);
extern void wifi_api_unlock(void);
extern int pp_post(uint32_t, void *);

int ieee80211_timer_process(uint32_t event, uint32_t type, void *arg)
{
    int lock_result = wifi_api_lock();
    if (lock_result != 0) {
        wifi_log(1u, 0x10000u, 1u,
                 "timeout but fail to get lock, type=%d", (int)type);
        return lock_result;
    }

    if (wifi_get_init_state() != 3) {
        wifi_api_unlock();
        wifi_log(1u, 0x10000u, 1u,
                 "timeout when WiFi un-init, type=%d", (int)type);
        return ESP_ERR_WIFI_NOT_INIT;
    }

    struct net80211_timer_msg *timer = g_osi_funcs_p->_wifi_malloc(sizeof *timer);
    if (timer == NULL) {
        wifi_api_unlock();
        wifi_log(6u, 0x10000u, 1u,
                 "fail to alloc timer, type=%d", (int)type);
        return -1;
    }

    timer->type = (uint8_t)type;
    timer->arg = arg;

    int post_result = pp_post(event, timer);
    wifi_api_unlock();
    if (post_result == 0)
        return 0;

    g_osi_funcs_p->_free(timer);
    wifi_log(6u, 0x10000u, 1u, "fail to post timer, type=%d", (int)type);
    return -1;
}
