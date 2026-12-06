/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ieee80211_sta_new_state(struct ieee80211com *, uint32_t, uint32_t);
extern void ieee80211_send_mgmt(void *, uint32_t, uint32_t);
extern int ieee80211_alloc_challenge(struct net80211_vap *);

void sta_auth_shared(struct net80211_node *ni, uint32_t unused1,
                     const uint8_t *ie, const uint8_t *end,
                     uint32_t unused4, uint32_t unused5,
                     uint32_t seq, uint32_t status)
{
    struct net80211_vap *vap;
    const uint8_t *challenge = NULL;
    uintptr_t start_addr;
    uintptr_t end_addr;
    uint8_t auth_mode;

    (void)unused1;
    (void)unused4;
    (void)unused5;

    if (ni == NULL)
        return;

    vap = ni->vap;
    if (vap == NULL)
        return;

    if (status == 13u) {
        g_ic.sta_security.dot11_authmode = 2;
        wifi_log(1, 4, 4, "invalid status %d in shared auth response, retry auth request", 13u);
        ieee80211_send_mgmt(ni, 176, 1);
        return;
    }

    if ((vap->flags & NET80211_VAP_F_PRIVACY) == 0)
        goto reject;

    auth_mode = g_ic.sta_security.dot11_authmode;
    if (auth_mode != 2u && auth_mode != 4u)
        goto reject;

    start_addr = (uintptr_t)ie;
    end_addr = (uintptr_t)end;
    if (start_addr + 1u < end_addr) {
        if ((int32_t)ie[1] + 1 >= (int32_t)(end_addr - start_addr))
            goto reject;
        if (ie[0] == IEEE80211_ELEMID_CHALLENGE)
            challenge = ie;
    } else if (start_addr == end_addr && seq == 2u && status == 0u) {
        return;
    }

    if ((seq == 2u || seq == 3u) &&
        (challenge == NULL || challenge[1] != IEEE80211_CHALLENGE_LEN))
        goto reject;

    if (seq == 2u) {
        if (ieee80211_alloc_challenge(vap) != 0) {
            memcpy(vap->challenge, challenge + 2, challenge[1]);
            wifi_log(1, 4, 4, "auth_shared: sta send auth, seq=%d", 3u);
            ieee80211_send_mgmt(ni, 176, 3);
        }
    } else if (seq == 4u) {
        void *buf = vap->challenge;
        if (buf != NULL) {
            g_osi_funcs_p->_free(buf);
            vap->challenge = NULL;
        }
        if (status == 0u)
            ieee80211_sta_new_state(&g_ic, NET80211_S_ASSOC, 0);
    }
    return;

reject:
    if (vap->state == NET80211_S_AUTH)
        ieee80211_sta_new_state(&g_ic, NET80211_S_INIT, 1536);
}
