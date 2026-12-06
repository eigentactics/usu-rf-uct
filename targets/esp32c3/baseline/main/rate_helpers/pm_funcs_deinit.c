/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/osi_funcs.h"
#include "pp/beacon_offset.h"

int pm_funcs_deinit(void)
{
    struct pm_beacon_offset_funcs *funcs = ptr_beacon_offset_funcs;

    if (funcs != NULL) {
        g_osi_funcs_p->_free(funcs);
        ptr_beacon_offset_funcs = NULL;
    }

    return 0;
}
