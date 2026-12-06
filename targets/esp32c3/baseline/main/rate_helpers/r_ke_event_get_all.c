/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_event_env[];

uint32_t r_ke_event_get_all(void)
{
    uint32_t events;
    __asm__ volatile ("lw %0, 0(%1)"
                      : "=r" (events)
                      : "r" (ke_event_env)
                      : "memory");
    return events;
}
