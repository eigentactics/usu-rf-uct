/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t Plcp0AddrGet(uint32_t input)
{
    static const uint32_t addresses[27] = {
        0x60033cc0u, 0x60033cb8u, 0x60033cb0u,
        0x60033d08u, 0x60033d08u, 0x60033d08u, 0x60033d08u,
        0x60033d08u, 0x60033d08u, 0x60033d08u,
        0x60033d00u, 0x60033cf8u, 0x60033cf0u, 0x60033ce8u,
        0x60033ce0u, 0x60033cd8u, 0x60033cd0u,
        0x60033d08u, 0x60033d08u, 0x60033d08u,
        0x60033d00u, 0x60033cf8u, 0x60033cf0u, 0x60033ce8u,
        0x60033ce0u, 0x60033cd8u, 0x60033cd0u
    };
    uint32_t index = input - 1u;

    return index < 27u ? addresses[index] : 0x60033d08u;
}
