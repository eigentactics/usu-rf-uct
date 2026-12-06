/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];

uint32_t r_ke_timer_active(uint32_t timer_id, uint32_t task_id)
{
    uint32_t node = *(const volatile uint32_t *)(const void *)(ke_env + 16);

    while (node != 0) {
        uintptr_t addr = (uintptr_t)node;

        if ((uint32_t)*(const volatile uint16_t *)(addr + 4) == timer_id &&
            (uint32_t)*(const volatile uint16_t *)(addr + 6) == task_id) {
            return 1;
        }

        node = *(const volatile uint32_t *)addr;
    }

    return 0;
}
