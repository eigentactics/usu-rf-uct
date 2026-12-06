/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/offchan.h"

/* Forwards a received action frame to the in-flight request's rx_cb. */
int offchan_recv_action(void *arg0, void *arg1, void *arg2, void *arg3)
{
    int (*rx_cb)(void *, void *, void *, void *) =
        (int (*)(void *, void *, void *, void *))g_offchan_ctx.context;

    if (rx_cb == NULL)
        return -1;

    return rx_cb(arg0, arg1, arg2, arg3);
}
