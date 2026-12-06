/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>

#include "net80211/osi_funcs.h"

extern void *pp_wdev_funcs;

void wdev_funcs_deinit(void)
{
    void *funcs = pp_wdev_funcs;

    if (funcs != NULL) {
        g_osi_funcs_p->_free(funcs);
        pp_wdev_funcs = NULL;
    }
}
