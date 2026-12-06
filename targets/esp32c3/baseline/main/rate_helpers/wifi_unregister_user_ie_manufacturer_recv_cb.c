/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"

void wifi_unregister_user_ie_manufacturer_recv_cb(void)
{
    g_ic.user_ie_mfr_recv_cb = NULL;
}
