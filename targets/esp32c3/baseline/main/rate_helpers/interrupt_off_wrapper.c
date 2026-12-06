/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t esprv_intc_int_disable(uint32_t mask);

uint32_t interrupt_off_wrapper(uint32_t interrupt)
{
    return esprv_intc_int_disable(UINT32_C(1) << (interrupt & UINT32_C(31)));
}
