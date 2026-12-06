/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern void *g_wifi_global_lock;
extern int wifi_init_completed(void);

int esp_wifi_set_storage(uint32_t storage)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (storage > 1u)
        return 258;

    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    g_ic.storage = (uint8_t)storage;
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);

    return 0;
}
