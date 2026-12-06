/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];

uint32_t r_ke_mem_is_in_heap(uint32_t heap, uint32_t address)
{
    const uint8_t *p = ke_env + (heap * 4u + 24u);
    uint32_t start = (uint32_t)p[0]
                   | ((uint32_t)p[1] << 8)
                   | ((uint32_t)p[2] << 16)
                   | ((uint32_t)p[3] << 24);

    if (address < start)
        return 0;

    const uint8_t *q = ke_env + (heap * 2u + 40u);
    uint32_t size = (uint32_t)q[0] | ((uint32_t)q[1] << 8);
    uint32_t end = start + size;

    return address <= end;
}
