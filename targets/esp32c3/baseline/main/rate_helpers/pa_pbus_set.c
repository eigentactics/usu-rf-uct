/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static inline void pa_pbus_write(volatile uint32_t *control,
                                 volatile uint32_t *data,
                                 uint32_t index, uint32_t word)
{
    *data = word;

    uint32_t value = *control;
    *control = (value & UINT32_C(0xfffc00ff)) |
               (UINT32_C(0x00020000) + (index << 8));

    value = *control;
    *control = value & UINT32_C(0xfffcffff);
}

uint32_t pa_pbus_set(uint32_t first, uint32_t second)
{
    volatile uint32_t *const index_reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x600060e8);
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x600060c8);
    volatile uint32_t *const data =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x600060cc);
    volatile uint32_t words[256];

    uint32_t start = *index_reg & UINT32_C(0xff);
    uint32_t value = *index_reg;
    *index_reg = (value & UINT32_C(0xffff00ff)) |
                 (((start + 2u) & UINT32_C(0xff)) << 8);

    words[start] = (first << 9) | UINT32_C(0x004401ff);
    words[start + 1u] = UINT32_C(0x00f30000);
    words[start + 2u] = 0;

    for (uint32_t i = start; i != start + 3u; ++i)
        pa_pbus_write(control, data, i, words[i]);

    start = (*index_reg >> 16) & UINT32_C(0xff);
    value = *index_reg;
    *index_reg = (value & UINT32_C(0x00ffffff)) | ((start + 1u) << 24);

    words[start] = (second << 9) | UINT32_C(0x004401ff);
    words[start + 1u] = 0;

    for (uint32_t i = start; i != start + 2u; ++i)
        pa_pbus_write(control, data, i, words[i]);

    return UINT32_C(0xfffc00ff);
}
