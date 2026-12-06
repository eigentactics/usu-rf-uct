/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ieee80211_tx_mgt_cb(void);
extern void ic_register_tx_cb(void (*)(void), uint32_t, uint32_t);

void ieee80211_proto_attach(uint8_t *ic)
{
    volatile uint32_t *field12 = (volatile uint32_t *)(ic + 12);
    volatile uint32_t *field28 = (volatile uint32_t *)(ic + 28);

    *field12 = UINT32_C(1);
    *field28 = *field28 | UINT32_C(0x00040000);
    ic_register_tx_cb(ieee80211_tx_mgt_cb, 2, 0);
}
