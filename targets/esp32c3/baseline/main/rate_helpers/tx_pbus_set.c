/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static void tx_pbus_write(uint32_t index, uint32_t command)
{
    volatile uint32_t *const data = (volatile uint32_t *)(uintptr_t)0x600060ccu;
    volatile uint32_t *const ctrl = (volatile uint32_t *)(uintptr_t)0x600060c8u;

    *data = command;
    uint32_t value = *ctrl;
    *ctrl = (value & 0xfffc00ffu) | (0x00020000u + (index << 8));
    value = *ctrl;
    *ctrl = value & 0xfffcffffu;
}

uint32_t tx_pbus_set(uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    volatile uint32_t *const bounds =
        (volatile uint32_t *)(uintptr_t)0x600060e4u;
    const uint32_t commands[8] = {
        (a << 9) | 0x000401ffu,
        (b << 9) | 0x001401ffu,
        0x00f00000u,
        0x00f10000u,
        0x00f20000u,
        0u, 0u, 0u
    };

    uint32_t index = *bounds & 0xffu;
    uint32_t value = *bounds;
    *bounds = (value & 0xffff00ffu) | (((index + 7u) & 0xffu) << 8);

    for (uint32_t i = 0; i < 8u; ++i)
        tx_pbus_write(index + i, commands[i]);

    index = (*bounds >> 16) & 0xffu;
    value = *bounds;
    *bounds = (value & 0x00ffffffu) | ((index + 1u) << 24);

    tx_pbus_write(index, (c << 9) | 0x000401ffu);
    tx_pbus_write(index + 1u, (d << 9) | 0x001401ffu);

    return 0xfffc00ffu;
}
