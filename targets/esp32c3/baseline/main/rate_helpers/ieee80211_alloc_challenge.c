/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Allocates the 128-byte shared-key challenge text once per interface. */
int ieee80211_alloc_challenge(struct net80211_vap *vap)
{
    void *volatile *const challenge = (void *volatile *)&vap->challenge;

    if (*challenge == NULL) {
        void *p = g_osi_funcs_p->_wifi_malloc(128);
        *challenge = p;

        if (p == NULL)
            wifi_log(1, 4, 1, "alloc challenge: out of memory!");
    }

    return *challenge != NULL;
}
