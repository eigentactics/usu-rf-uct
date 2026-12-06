/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "pp/mac_regs.h"

extern struct net80211_node *cnx_node_alloc(const uint8_t *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ieee80211_send_deauth_no_bss(void *, const uint8_t *, uint32_t);
/* Retail callers leave a second, ignored argument in a1. */
extern void ieee80211_psq_init(struct net80211_psq *, uint32_t);
extern void hostap_handle_timer(void *);

/* Use a non-builtin C identifier to retain the external memcpy call. */
extern void *copy_sta_address(void *, const void *, size_t) __asm__("memcpy");

void create_new_bss_for_sa_query_failed_sta(const uint8_t *mac)
{
    struct net80211_vap *ap = net80211_ap_vap();
    struct net80211_node *ni = cnx_node_alloc(mac);

    if (ni == NULL) {
        wifi_log(1, 4, 1, "max connection, deauth!");
        ieee80211_send_deauth_no_bss(ap->nodes[0], mac, 5);
        return;
    }

    ni->auth_pending = 1;
    ni->last_rx_time = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    ni->is_mesh = 0;

    copy_sta_address(ni->macaddr, mac, 6);
    ieee80211_psq_init(&ni->psq_state, 0);

    g_osi_funcs_p->_timer_disarm(ni->inact_timer);
    g_osi_funcs_p->_timer_done(ni->inact_timer);
    g_osi_funcs_p->_timer_setfn(ni->inact_timer, (void *)hostap_handle_timer, ni);
    g_osi_funcs_p->_timer_arm(ni->inact_timer, 2000, 1);

    ni->flags |= UINT32_C(0x00020020);
}
