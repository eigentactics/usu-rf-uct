/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"

/* Keep the unsized byte views used by the retail-like -Os schedule. */
extern uint8_t ieee80211_cnx_attach_ic_bytes[] __asm__("g_ic");
extern uint8_t ieee80211_cnx_attach_cnx_bytes[] __asm__("g_cnxMgr");

extern void ic_register_tx_cb(void *, uint32_t, uint32_t);
extern void cnx_probe_rc_tx_cb(void *);

typedef uint8_t *cnx_ptr_slot __attribute__((__may_alias__));
typedef uint32_t cnx_word_slot __attribute__((__may_alias__));

void ieee80211_cnx_attach(void)
{
    memset(ieee80211_cnx_attach_cnx_bytes, 0,
           sizeof(struct net80211_cnx_mgr));
    *(cnx_ptr_slot *)ieee80211_cnx_attach_ic_bytes =
        ieee80211_cnx_attach_cnx_bytes;
    *(cnx_word_slot *)ieee80211_cnx_attach_cnx_bytes = 2u;
    ieee80211_cnx_attach_cnx_bytes[
        NET80211_CNX_OFFSET(rc_metric_flags)] = 15u;
    ic_register_tx_cb((void *)cnx_probe_rc_tx_cb, 0u, 1u);
}
