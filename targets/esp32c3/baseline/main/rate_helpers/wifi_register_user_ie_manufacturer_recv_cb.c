/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

int wifi_register_user_ie_manufacturer_recv_cb(void *cb)
{
    if (!cb)
        return -1;

    g_ic.user_ie_mfr_recv_cb = cb;
    return 0;
}
