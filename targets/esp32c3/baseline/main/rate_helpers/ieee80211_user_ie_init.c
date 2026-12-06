/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"

/* Use a separate C identifier so the compiler retains the external call. */
extern void *user_ie_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t ie_word_t __attribute__((__may_alias__));

#define CLEAR32(lvalue) (*(volatile ie_word_t *)&(lvalue) = 0)

/* Forget every user, vendor and vendor-callback IE registration. */
void ieee80211_user_ie_init(void)
{
    CLEAR32(g_ic.user_ie[0]);
    CLEAR32(g_ic.user_ie[1]);
    CLEAR32(g_ic.user_ie[2]);
    CLEAR32(g_ic.user_ie[3]);
    CLEAR32(g_ic.user_ie[4]);
    CLEAR32(g_ic.user_ie_mfr_recv_cb);

    (void)user_ie_memset(g_ic.vnd_ie, 0, sizeof g_ic.vnd_ie);

    CLEAR32(g_ic.vnd_ie_cb);
    CLEAR32(g_ic.vnd_ie_cb_ctx);
    CLEAR32(g_ic.vnd_ie_cb_with_ret);
    CLEAR32(g_ic.vnd_ie_cb_with_ret_ctx);
}
