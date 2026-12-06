/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"

extern void *s_wifi_api_lock;
extern int current_task_is_wifi_task(void);

int wifi_api_unlock(void)
{
    if (current_task_is_wifi_task() == 0) {
        void *lock = s_wifi_api_lock;
        if (lock != 0)
            g_osi_funcs_p->_mutex_unlock(lock);
    }

    return 0;
}
