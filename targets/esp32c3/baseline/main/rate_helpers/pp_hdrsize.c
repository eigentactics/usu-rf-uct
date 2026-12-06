/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t pp_hdrsize(uint32_t addr)
{
    const uint8_t *frame = (const uint8_t *)(uintptr_t)addr;
    uint32_t size = ((frame[1] & 0x03u) == 0x03u) ? 30u : 24u;

    if ((frame[0] & 0x8cu) == 0x88u)
        size += 2u;

    return size;
}
