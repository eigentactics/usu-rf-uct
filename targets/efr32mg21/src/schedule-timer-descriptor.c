/*
 * Reconstructed EFR32xG21 RAIL timer descriptor scheduling.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "timer-driver-node.h"

extern uint32_t CORE_EnterAtomic(void);
extern void CORE_ExitAtomic(uint32_t state);
extern uint32_t sli_rail_a741044b416d54c41874013f6f8e3672(const struct timer_node *timer);
extern uint32_t sli_rail_47ca1afb9bdf7beb1cf53c552f662e9e(void);
extern uint32_t sli_rail_1df40cba4c05737196028c0eb242c896(struct timer_node *timer);
extern void sli_rail_2af208258cadf4bd85c12ebb02c90137(uint32_t now);

uint32_t sli_rail_e2c55c14e1f5adab2d585f317054a417(struct timer_node *timer, uint32_t expires, uint32_t mode,
                                                 uint32_t period, timer_callback_t callback, uint8_t priority,
                                                 void *context)
{
    sli_rail_a741044b416d54c41874013f6f8e3672(timer);
    uint32_t atomic = CORE_EnterAtomic();
    uint32_t now = sli_rail_47ca1afb9bdf7beb1cf53c552f662e9e();
    sli_rail_a741044b416d54c41874013f6f8e3672(timer);
    if (timer->active) {
        sli_rail_1df40cba4c05737196028c0eb242c896(timer);
        timer->pending = 0;
    }
    if (mode == 1) {
        if (expires == 0) {
            if (period) {
                CORE_ExitAtomic(atomic);
                return 33;
            }
            if (callback) {
                callback(timer, now, context);
            }
            CORE_ExitAtomic(atomic);
            return 0;
        }
        expires += now;
    } else if (expires == now) {
        CORE_ExitAtomic(atomic);
        return 33;
    }
    if (expires - now > UINT32_C(0xbffffffc)) {
        CORE_ExitAtomic(atomic);
        return 33;
    }
    timer->active = 1;
    timer->expires = expires;
    timer->period = period;
    timer->callback = callback;
    timer->priority = priority;
    timer->context = context;
    sli_rail_2af208258cadf4bd85c12ebb02c90137(now);
    CORE_ExitAtomic(atomic);
    return 0;
}
