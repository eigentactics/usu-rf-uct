/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

void clear_ic_key(uint32_t index)
{
    if (index > 24u)
        return;
    void *key = g_ic.keys[index];
    if (key != NULL) {
        g_osi_funcs_p->_free(key);
        g_ic.keys[index] = NULL;
    }
}
