/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static void rx_pbus_write(uint32_t index, uint32_t command)
{
    volatile uint32_t *const data =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x600060cc);
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x600060c8);

    *data = command;
    uint32_t value = *control;
    *control = (value & UINT32_C(0xfffc00ff)) |
               ((index << 8) + UINT32_C(0x00020000));
    value = *control;
    *control = value & UINT32_C(0xfffcffff);
}

uint32_t rx_pbus_set(uint32_t arg0, uint32_t arg1,
                     uint32_t arg2, uint32_t arg3)
{
    volatile uint32_t *const config =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x600060e0);
    const uint32_t commands[4] = {
        (arg0 << 9) | UINT32_C(0x000401ff),
        (arg1 << 9) | UINT32_C(0x001401ff),
        UINT32_C(0x00f50000),
        UINT32_C(0x00f60000)
    };

    uint32_t start = *config & UINT32_C(0xff);
    uint32_t value = *config;
    *config = (value & UINT32_C(0xffff00ff)) |
              (((start + 3u) & UINT32_C(0xff)) << 8);

    for (uint32_t i = 0; i < 4u; ++i)
        rx_pbus_write(start + i, commands[i]);

    start = (*config >> 16) & UINT32_C(0xff);
    value = *config;
    *config = (value & UINT32_C(0x00ffffff)) | ((start + 1u) << 24);

    rx_pbus_write(start, (arg2 << 9) | UINT32_C(0x000401ff));
    rx_pbus_write(start + 1u, (arg3 << 9) | UINT32_C(0x001401ff));

    return UINT32_C(0xfffc00ff);
}
