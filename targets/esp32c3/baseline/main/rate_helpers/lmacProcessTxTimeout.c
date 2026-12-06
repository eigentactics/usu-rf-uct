/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t hal_mac_get_txq_state(uint32_t);
extern void lmacDisableTransmit(uint8_t);
extern int __ctzsi2(uint32_t);

/* The pinned RV32 call site passes the queue bit mask in a1. */
extern void hal_mac_clr_txq_state(uint32_t, uint32_t);

void lmacProcessTxTimeout(void)
{
    uint32_t pending = hal_mac_get_txq_state(1u);

    while (pending != 0u) {
        unsigned int queue = (unsigned int)__ctzsi2(pending);
        lmacDisableTransmit((uint8_t)queue);

        uint32_t mask = UINT32_C(1) << queue;
        pending &= ~mask;
        hal_mac_clr_txq_state(1u, mask);
    }
}
