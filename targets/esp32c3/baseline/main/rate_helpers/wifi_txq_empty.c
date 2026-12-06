/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "net80211/osi_funcs.h"

extern void *g_wifi_global_lock;
extern int ic_txq_empty(void);

int wifi_txq_empty(void)
{
    int32_t (*lock)(void *);
    int32_t (*unlock)(void *);

    memcpy(&lock, &g_osi_funcs_p->_mutex_lock, sizeof lock);
    lock(g_wifi_global_lock);

    int result = ic_txq_empty();

    memcpy(&unlock, &g_osi_funcs_p->_mutex_unlock, sizeof unlock);
    unlock(g_wifi_global_lock);

    return result;
}
