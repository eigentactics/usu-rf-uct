/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"

extern void ieee80211_freedom_inside_cb(uint8_t *);
extern void ic_register_tx_cb(void (*)(uint8_t *), uint32_t, uint32_t);

void ieee80211_freedom_init(void)
{
    /* Retail clears the pointer with four byte stores. */
    volatile uint8_t *cb = (volatile uint8_t *)&g_ic.raw_80211_tx_cb;
    cb[0] = 0;
    cb[1] = 0;
    cb[2] = 0;
    cb[3] = 0;
    ic_register_tx_cb(ieee80211_freedom_inside_cb, 8, 0);
}
