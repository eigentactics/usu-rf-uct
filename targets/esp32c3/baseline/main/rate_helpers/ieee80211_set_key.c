/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

int ieee80211_set_key(uint32_t index, void *key)
{
    if (index > 24u || key == NULL)
        return 0;
    void *old_key = g_ic.keys[index];
    if (old_key == key)
        return 1;
    if (old_key != NULL)
        g_osi_funcs_p->_free(old_key);
    g_ic.keys[index] = key;
    return 1;
}
