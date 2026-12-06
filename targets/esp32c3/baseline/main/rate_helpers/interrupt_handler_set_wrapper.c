/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t intr_handler_set(void);

uint32_t interrupt_handler_set_wrapper(void)
{
    return intr_handler_set();
}
