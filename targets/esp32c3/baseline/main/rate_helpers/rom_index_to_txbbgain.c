/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rom_index_to_txbbgain(uint32_t index)
{
    static const uint16_t gains[5] = {0x0000, 0x0040, 0x0080, 0x0100, 0x0020};

    return index < 5u ? gains[index] : 0x0040u;
}
