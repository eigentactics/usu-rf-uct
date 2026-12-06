/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t hal_mac_get_txq_state(uint32_t);
extern void hal_mac_txq_disable(uint32_t);
extern int __ctzsi2(uint32_t);

/* Use the argument lists observed at the RV32 call sites. */
extern void clear_txq_state(uint32_t, uint32_t)
    __asm__("hal_mac_clr_txq_state");
extern void process_collision(uint32_t)
    __asm__("lmacProcessCollision");

void lmacProcessCollisions_task(void)
{
    uint32_t pending = hal_mac_get_txq_state(0);

    while (pending != 0) {
        unsigned bit = (unsigned)__ctzsi2(pending);
        uint32_t queue = (uint8_t)bit;
        uint32_t mask = UINT32_C(1) << bit;

        hal_mac_txq_disable(queue);
        clear_txq_state(0, mask);
        pending &= ~mask;
        process_collision(queue);
    }
}
