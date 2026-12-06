/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_event_env[];

__attribute__((naked))
uint32_t r_ke_event_flush(void)
{
    /* The original leaves a0 unchanged. */
    __asm__(
        "lui a5, %hi(ke_event_env)\n\t"
        "sw zero, %lo(ke_event_env)(a5)\n\t"
        "ret\n\t"
    );
}
