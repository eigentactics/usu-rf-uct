/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/wdev.h"

void wdev_mac_sleep_deinit(void)
{
    void *volatile *slot = &wDevMacSleep.reg_buf;
    void *buffer = *slot;

    if (buffer != NULL) {
        g_osi_funcs_p->_free(buffer);
        *slot = NULL;
    }
}
