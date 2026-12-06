/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_rw_use_irq_fifo[];

uint32_t btdm_enable_irq_fifo(uint32_t value)
{
    s_rw_use_irq_fifo[0] = (uint8_t)value;
    return value;
}
