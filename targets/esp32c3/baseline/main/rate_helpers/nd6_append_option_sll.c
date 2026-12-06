/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t nd6_append_option(uint32_t, const void *, uint32_t);

uint32_t nd6_append_option_sll(uint32_t packet, uint32_t address)
{
    const uint8_t *sll = (const uint8_t *)(uintptr_t)address;
    _Alignas(8) uint8_t option[8];

    option[0] = 1;
    option[1] = 1;
    for (unsigned int i = 0; i < 6; ++i)
        option[i + 2] = sll[i];

    return nd6_append_option(packet, option, 8);
}
