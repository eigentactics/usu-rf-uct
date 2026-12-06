/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/funcs.h"
#include "net80211/ic.h"

int ap_rx_cb(void *arg0, void *arg1, void *arg2)
{
    typedef int (*rx_fn)(void *, void *, void *, void *, int);
    rx_fn rx;

    memcpy(&rx, &net80211_funcs->hostap_input, sizeof rx);
    return rx(g_ic.ap_vif, arg0, arg1, arg2, 0);
}
