/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t SnifGlob[32];

uint32_t sc_get_status(void)
{
    if (SnifGlob[17] != 1u)
        return 0u;

    return SnifGlob[18] == 1u ? 4u : 1u;
}
