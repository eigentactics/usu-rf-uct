/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rom_txbbgain_to_index(uint32_t gain)
{
    switch (gain) {
    case 32u:  return 4u;
    case 64u:  return 1u;
    case 128u: return 2u;
    case 256u: return 3u;
    default:   return 0u;
    }
}
