/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uint32_t (*em_base_fn_t)(uint32_t);

uint32_t r_rw_v9_init_em_radio_table(void)
{
    static const uint32_t radio_table[] = {
        0x06040200u, 0x0e0c0a08u, 0x16141210u, 0x1e1c1a18u,
        0x26242220u, 0x2e2c2a28u, 0x36343230u, 0x3e3c3a38u,
        0x46444240u, 0x4e4c4a48u, 0x07050301u, 0x0f0d0b09u,
        0x17151311u, 0x1f1d1b19u, 0x27252321u, 0x2f2d2b29u,
        0x37353331u, 0x3f3d3b39u, 0x47454341u, 0x004d4b49u
    };
    uint32_t base = 0;

    /* Reload the callback and obtain the base separately for each write. */
    for (uint32_t i = 0; i < sizeof radio_table / sizeof radio_table[0]; ++i) {
        em_base_fn_t get_base = (em_base_fn_t)(uintptr_t)r_plf_funcs_p[47];
        base = get_base(0);
        *(volatile uint32_t *)((uintptr_t)base + 4u * i) = radio_table[i];
    }

    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60031078u;
    uint32_t value = *reg;
    *reg = value & 0xffff0000u;

    return base;
}
