/*
 * Reconstructed EFR32xG21 RAIL timer queue deactivation.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "timer-driver-node.h"

extern uint32_t CORE_EnterAtomic(void);
extern void CORE_ExitAtomic(uint32_t state);
extern uint32_t sli_rail_a741044b416d54c41874013f6f8e3672(const struct timer_node *timer);
extern uint32_t sli_rail_47ca1afb9bdf7beb1cf53c552f662e9e(void);
extern void sli_rail_2af208258cadf4bd85c12ebb02c90137(uint32_t now);

uint32_t sli_rail_1df40cba4c05737196028c0eb242c896(struct timer_node *timer)
{
    sli_rail_a741044b416d54c41874013f6f8e3672(timer);
    uint32_t atomic = CORE_EnterAtomic();
    sli_rail_a741044b416d54c41874013f6f8e3672(timer);
    if (!timer->active) {
        CORE_ExitAtomic(atomic);
        return 14;
    }
    timer->active = 0;
    if (sli_rail_d620a81264ef4c96820fe504d41a4ec3 == timer) {
        sli_rail_2af208258cadf4bd85c12ebb02c90137(sli_rail_47ca1afb9bdf7beb1cf53c552f662e9e());
    }
    CORE_ExitAtomic(atomic);
    return 0;
}
