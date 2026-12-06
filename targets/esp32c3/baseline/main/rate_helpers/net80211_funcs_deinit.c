/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/funcs.h"
#include "net80211/osi_funcs.h"

int net80211_funcs_deinit(void)
{
    struct net80211_funcs *funcs = net80211_funcs;

    if (funcs != 0) {
        g_osi_funcs_p->_free(funcs);
        net80211_funcs = 0;
    }

    return 0;
}
