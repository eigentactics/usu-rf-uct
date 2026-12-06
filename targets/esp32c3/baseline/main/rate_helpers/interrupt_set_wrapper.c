/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void esprv_intc_int_set_priority(uint32_t interrupt, uint32_t priority);

/* The original tail call passes the callee's a0 through as the result. */
extern uint32_t esprv_intc_int_set_type(uint32_t interrupt, uint32_t type);

uint32_t interrupt_set_wrapper(uint32_t unused, uint32_t source,
                               uint32_t interrupt, uint32_t priority)
{
    (void)unused;

    uint32_t address = (source + UINT32_C(0x18030800)) << 2;
    *(volatile uint32_t *)(uintptr_t)address = interrupt;

    esprv_intc_int_set_priority(interrupt, priority);
    return esprv_intc_int_set_type(interrupt, 0);
}
