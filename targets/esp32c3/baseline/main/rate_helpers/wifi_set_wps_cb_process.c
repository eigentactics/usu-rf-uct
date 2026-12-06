/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

int wifi_set_wps_cb_process(void *arg)
{
    void *old = g_ic.wps_cb;
    void *replacement;
    if (old != NULL)
        g_osi_funcs_p->_free(old);
    memcpy(&replacement, (const uint8_t *)arg + 12, sizeof replacement);
    g_ic.wps_cb = replacement;
    return 0;
}
