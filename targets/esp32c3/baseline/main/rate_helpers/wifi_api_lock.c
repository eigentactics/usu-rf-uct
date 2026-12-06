/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"

extern void *s_wifi_api_lock;
extern int current_task_is_wifi_task(void);

int wifi_api_lock(void)
{
    if (s_wifi_api_lock == 0) {
        struct wifi_osi_funcs *osi = g_osi_funcs_p;
        if (osi == 0)
            return 0x3001;

        void *mutex = osi->_recursive_mutex_create();
        s_wifi_api_lock = mutex;
        if (mutex == 0)
            return 0x101;
    }

    if (current_task_is_wifi_task() == 0) {
        g_osi_funcs_p->_mutex_lock(s_wifi_api_lock);
    }

    return 0;
}
