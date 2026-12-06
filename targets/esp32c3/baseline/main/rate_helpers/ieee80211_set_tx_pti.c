/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include "net80211/ebuf.h"
#include "net80211/osi_funcs.h"

/* The OS adapter table as the pointer array this body was built with. */
extern void **pti_osi __asm__("g_osi_funcs_p");

void ieee80211_set_tx_pti(struct net80211_ebuf *tx, uint32_t value)
{
    typedef void (*get_pti_fn)(uint32_t, uint8_t *);
    get_pti_fn get_pti = (get_pti_fn)pti_osi[offsetof(struct wifi_osi_funcs, _coex_pti_get) / sizeof(void *)];
    uint8_t pti = 0;
    get_pti(value, &pti);

    struct net80211_txdesc *desc = tx->txdesc;
    desc->pti = pti;
    desc->pti_valid = 1;
}
