/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t sc_decode_data_part_0(uint32_t, uint32_t, uint32_t)
    __asm__("sc_decode_data.part.0");

uint32_t sc_decode_data(uint32_t a0, uint32_t a1, uint32_t a2)
{
    if (a1 == 0 || a2 == 0)
        return 0;

    return sc_decode_data_part_0(a0, a1, a2);
}
