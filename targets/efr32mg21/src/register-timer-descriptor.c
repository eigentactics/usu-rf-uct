/*
 * Reconstructed EFR32xG21 RAIL timer registration.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "timer-driver-node.h"

extern void *timer_memset(void *destination, int value, size_t length) __asm__("memset");
extern uint32_t CORE_EnterAtomic(void);
extern void CORE_ExitAtomic(uint32_t state);
extern uint32_t sli_rail_a741044b416d54c41874013f6f8e3672(const struct timer_node *timer);

uint32_t sli_rail_03a02e949ccb07bdf2c116a95bc1063d(struct timer_node *timer)
{
    if (!timer) {
        return 33;
    }
    timer_memset(timer, 0, sizeof(*timer));
    uint32_t atomic = CORE_EnterAtomic();
    if (sli_rail_a741044b416d54c41874013f6f8e3672(timer)) {
        CORE_ExitAtomic(atomic);
        return 2;
    }

    struct timer_node *volatile *link = &sli_rail_d620a81264ef4c96820fe504d41a4ec3;
    for (struct timer_node *node = *link; node; node = *link) {
        link = &node->next;
    }
    *link = timer;
    uint32_t count = sli_rail_3cd6e3eb26b79066c57acbc15bb361a0;
    timer->next = 0;
    sli_rail_3cd6e3eb26b79066c57acbc15bb361a0 = count + 1u;
    CORE_ExitAtomic(atomic);
    return 0;
}
